-- Navigate the Slip - Supabase Database Schema
-- Run this script in your Supabase SQL editor to set up the database

-- Enable UUID extension if not already enabled
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Create game_sessions table
CREATE TABLE IF NOT EXISTS game_sessions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    topic TEXT NOT NULL,
    current_room INTEGER DEFAULT 1 CHECK (current_room >= 1 AND current_room <= 3),
    spy_position INTEGER CHECK (spy_position >= 1),
    is_complete BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    completed_at TIMESTAMP WITH TIME ZONE NULL
);

-- Create game_images table
CREATE TABLE IF NOT EXISTS game_images (
    id SERIAL PRIMARY KEY,
    session_id UUID NOT NULL REFERENCES game_sessions(id) ON DELETE CASCADE,
    player_number INTEGER NOT NULL CHECK (player_number >= 1),
    image_data TEXT NOT NULL, -- Base64 encoded image or URL
    is_spy BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Create indexes for better performance
CREATE INDEX IF NOT EXISTS idx_game_sessions_created_at ON game_sessions(created_at);
CREATE INDEX IF NOT EXISTS idx_game_sessions_is_complete ON game_sessions(is_complete);
CREATE INDEX IF NOT EXISTS idx_game_images_session_id ON game_images(session_id);
CREATE INDEX IF NOT EXISTS idx_game_images_player_number ON game_images(session_id, player_number);

-- Create a compound index for efficient queries
CREATE INDEX IF NOT EXISTS idx_game_images_session_player ON game_images(session_id, player_number);

-- Create function to automatically update updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Create trigger to automatically update updated_at
CREATE TRIGGER update_game_sessions_updated_at 
    BEFORE UPDATE ON game_sessions 
    FOR EACH ROW 
    EXECUTE FUNCTION update_updated_at_column();

-- Create view for game statistics (optional, useful for analytics)
CREATE OR REPLACE VIEW game_statistics AS
SELECT 
    DATE(created_at) as game_date,
    COUNT(*) as total_sessions,
    COUNT(CASE WHEN is_complete = true THEN 1 END) as completed_sessions,
    COUNT(CASE WHEN current_room = 1 THEN 1 END) as room_1_sessions,
    COUNT(CASE WHEN current_room = 2 THEN 1 END) as room_2_sessions,
    COUNT(CASE WHEN current_room = 3 THEN 1 END) as room_3_sessions,
    AVG(CASE WHEN completed_at IS NOT NULL 
        THEN EXTRACT(EPOCH FROM (completed_at - created_at))/60 
        END) as avg_completion_time_minutes
FROM game_sessions 
GROUP BY DATE(created_at)
ORDER BY game_date DESC;

-- Create function to clean up old sessions (can be called periodically)
CREATE OR REPLACE FUNCTION cleanup_old_sessions(hours_threshold INTEGER DEFAULT 24)
RETURNS INTEGER AS $$
DECLARE
    deleted_count INTEGER;
BEGIN
    -- Delete sessions older than threshold
    DELETE FROM game_sessions 
    WHERE created_at < (NOW() - INTERVAL '1 hour' * hours_threshold);
    
    GET DIAGNOSTICS deleted_count = ROW_COUNT;
    
    RETURN deleted_count;
END;
$$ LANGUAGE plpgsql;

-- Create function to get session with images (useful for API)
CREATE OR REPLACE FUNCTION get_session_with_images(session_uuid UUID)
RETURNS TABLE(
    session_id UUID,
    topic TEXT,
    current_room INTEGER,
    spy_position INTEGER,
    is_complete BOOLEAN,
    created_at TIMESTAMP WITH TIME ZONE,
    images JSONB
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        gs.id,
        gs.topic,
        gs.current_room,
        gs.spy_position,
        gs.is_complete,
        gs.created_at,
        COALESCE(
            json_agg(
                json_build_object(
                    'player_number', gi.player_number,
                    'image_data', gi.image_data,
                    'is_spy', gi.is_spy,
                    'created_at', gi.created_at
                ) ORDER BY gi.player_number
            ) FILTER (WHERE gi.id IS NOT NULL),
            '[]'::json
        )::jsonb as images
    FROM game_sessions gs
    LEFT JOIN game_images gi ON gs.id = gi.session_id
    WHERE gs.id = session_uuid
    GROUP BY gs.id, gs.topic, gs.current_room, gs.spy_position, gs.is_complete, gs.created_at;
END;
$$ LANGUAGE plpgsql;

-- Insert some test data for development (optional - remove for production)
-- This can help verify the setup is working correctly
INSERT INTO game_sessions (id, topic, current_room, spy_position, is_complete) 
VALUES 
    (uuid_generate_v4(), 'Test Topic 1', 1, 2, false),
    (uuid_generate_v4(), 'Test Topic 2', 2, 3, false)
ON CONFLICT DO NOTHING;

-- Grant necessary permissions (adjust based on your security requirements)
-- These permissions allow your application to read/write data

-- For authenticated users (if using Supabase auth)
-- ALTER TABLE game_sessions ENABLE ROW LEVEL SECURITY;
-- ALTER TABLE game_images ENABLE ROW LEVEL SECURITY;

-- Example RLS policies (uncomment and modify if using authentication)
-- CREATE POLICY "Users can create their own sessions" ON game_sessions
--     FOR INSERT WITH CHECK (auth.uid() IS NOT NULL);

-- CREATE POLICY "Users can view their own sessions" ON game_sessions
--     FOR SELECT USING (auth.uid() IS NOT NULL);

-- CREATE POLICY "Users can update their own sessions" ON game_sessions
--     FOR UPDATE USING (auth.uid() IS NOT NULL);

-- For anonymous access (current setup), ensure anon role has access
GRANT SELECT, INSERT, UPDATE, DELETE ON game_sessions TO anon;
GRANT SELECT, INSERT, UPDATE, DELETE ON game_images TO anon;
GRANT USAGE ON SEQUENCE game_images_id_seq TO anon;

-- Grant access to the statistics view
GRANT SELECT ON game_statistics TO anon;

-- Grant execute permissions on functions
GRANT EXECUTE ON FUNCTION cleanup_old_sessions TO anon;
GRANT EXECUTE ON FUNCTION get_session_with_images TO anon;

-- Create a simple health check function
CREATE OR REPLACE FUNCTION health_check()
RETURNS TEXT AS $$
BEGIN
    RETURN 'Database is healthy - ' || NOW()::TEXT;
END;
$$ LANGUAGE plpgsql;

GRANT EXECUTE ON FUNCTION health_check TO anon;

-- Final verification queries (can be run to test setup)
-- SELECT 'Setup completed successfully!' as status;
-- SELECT COUNT(*) as session_count FROM game_sessions;
-- SELECT COUNT(*) as image_count FROM game_images;

COMMIT;
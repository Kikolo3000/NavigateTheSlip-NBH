#!/usr/bin/env python3
"""
Navigate the Slip - Integration Verification Script
Ensures all components are properly integrated and ready to run
"""

import os
import sys
import json
import importlib.util
from pathlib import Path

class IntegrationVerifier:
    def __init__(self):
        self.root_dir = Path(__file__).parent
        self.backend_dir = self.root_dir / "backend"
        self.frontend_dir = self.root_dir / "frontend"
        self.errors = []
        self.warnings = []
        self.successes = []
        
    def check_directory_structure(self):
        """Verify project structure is correct"""
        print("\n🔍 Checking directory structure...")
        
        required_dirs = [
            self.backend_dir,
            self.frontend_dir,
            self.root_dir / "docs"
        ]
        
        for dir_path in required_dirs:
            if dir_path.exists():
                self.successes.append(f"✅ Directory exists: {dir_path.name}")
            else:
                self.errors.append(f"❌ Missing directory: {dir_path.name}")
    
    def check_backend_files(self):
        """Verify all backend files are present"""
        print("\n🔍 Checking backend files...")
        
        required_files = [
            "main.py",
            "game_logic.py",
            "prompts.py",
            "models.py",
            "db.py",
            "gemini_client.py",
            "config.py",
            "requirements.txt",
            "__init__.py"
        ]
        
        for file_name in required_files:
            file_path = self.backend_dir / file_name
            if file_path.exists():
                self.successes.append(f"✅ Backend file: {file_name}")
            else:
                self.errors.append(f"❌ Missing backend file: {file_name}")
    
    def check_frontend_files(self):
        """Verify all frontend files are present"""
        print("\n🔍 Checking frontend files...")
        
        required_files = [
            "index.html",
            "game.js",
            "style.css"
        ]
        
        for file_name in required_files:
            file_path = self.frontend_dir / file_name
            if file_path.exists():
                self.successes.append(f"✅ Frontend file: {file_name}")
            else:
                self.errors.append(f"❌ Missing frontend file: {file_name}")
    
    def check_root_files(self):
        """Verify all root files are present"""
        print("\n🔍 Checking root files...")
        
        required_files = [
            "README.md",
            ".env.example",
            "setup.sql",
            "run_local.sh",
            "run_local.bat",
            "test_api.py",
            "specs.md"
        ]
        
        for file_name in required_files:
            file_path = self.root_dir / file_name
            if file_path.exists():
                self.successes.append(f"✅ Root file: {file_name}")
            else:
                self.warnings.append(f"⚠️  Missing root file: {file_name}")
    
    def check_python_imports(self):
        """Verify Python modules can be imported"""
        print("\n🔍 Checking Python imports...")
        
        # Add backend to path
        sys.path.insert(0, str(self.backend_dir))
        
        modules_to_check = [
            "main",
            "game_logic",
            "prompts",
            "models",
            "db",
            "gemini_client",
            "config"
        ]
        
        for module_name in modules_to_check:
            try:
                spec = importlib.util.spec_from_file_location(
                    module_name, 
                    self.backend_dir / f"{module_name}.py"
                )
                if spec and spec.loader:
                    module = importlib.util.module_from_spec(spec)
                    # Don't execute, just check syntax
                    compile(open(self.backend_dir / f"{module_name}.py").read(), 
                           f"{module_name}.py", 'exec')
                    self.successes.append(f"✅ Python module valid: {module_name}")
                else:
                    self.errors.append(f"❌ Cannot load module: {module_name}")
            except SyntaxError as e:
                self.errors.append(f"❌ Syntax error in {module_name}: {e}")
            except Exception as e:
                self.warnings.append(f"⚠️  Import warning for {module_name}: {e}")
    
    def check_environment_setup(self):
        """Check for environment configuration"""
        print("\n🔍 Checking environment setup...")
        
        env_file = self.root_dir / ".env"
        env_example = self.root_dir / ".env.example"
        
        if env_example.exists():
            self.successes.append("✅ .env.example exists")
            
            # Read required variables from example
            with open(env_example, 'r') as f:
                example_vars = []
                for line in f:
                    if '=' in line and not line.strip().startswith('#'):
                        var_name = line.split('=')[0].strip()
                        example_vars.append(var_name)
                
                if example_vars:
                    print(f"   Required environment variables: {', '.join(example_vars)}")
        else:
            self.warnings.append("⚠️  No .env.example file found")
        
        if env_file.exists():
            self.successes.append("✅ .env file exists")
            
            # Check if required variables are set
            with open(env_file, 'r') as f:
                env_content = f.read()
                if 'GEMINI_API_KEY' in env_content and 'your_' not in env_content:
                    self.successes.append("✅ GEMINI_API_KEY appears to be configured")
                else:
                    self.warnings.append("⚠️  GEMINI_API_KEY may not be configured")
                    
                if 'SUPABASE_URL' in env_content and 'your_' not in env_content:
                    self.successes.append("✅ SUPABASE_URL appears to be configured")
                else:
                    self.warnings.append("⚠️  SUPABASE_URL may not be configured")
        else:
            self.warnings.append("⚠️  No .env file found - copy .env.example to .env and configure")
    
    def check_frontend_api_config(self):
        """Check if frontend is configured to connect to backend"""
        print("\n🔍 Checking frontend API configuration...")
        
        game_js_path = self.frontend_dir / "game.js"
        if game_js_path.exists():
            with open(game_js_path, 'r') as f:
                content = f.read()
                if 'http://localhost:8000' in content or 'API_BASE_URL' in content:
                    self.successes.append("✅ Frontend API URL configured")
                else:
                    self.warnings.append("⚠️  Frontend may need API URL configuration")
    
    def check_dependencies(self):
        """Check if required Python packages are listed"""
        print("\n🔍 Checking dependencies...")
        
        req_file = self.backend_dir / "requirements.txt"
        if req_file.exists():
            with open(req_file, 'r') as f:
                requirements = f.read()
                
                required_packages = [
                    'fastapi',
                    'uvicorn',
                    'google',  # For Gemini
                    'supabase',
                    'pydantic',
                    'python-dotenv'
                ]
                
                for package in required_packages:
                    if package in requirements.lower():
                        self.successes.append(f"✅ Package listed: {package}")
                    else:
                        self.warnings.append(f"⚠️  Package may be missing: {package}")
    
    def print_summary(self):
        """Print verification summary"""
        print("\n" + "="*60)
        print("📊 INTEGRATION VERIFICATION SUMMARY")
        print("="*60)
        
        if self.successes:
            print(f"\n✅ Successes ({len(self.successes)}):")
            for success in self.successes[:10]:  # Show first 10
                print(f"   {success}")
            if len(self.successes) > 10:
                print(f"   ... and {len(self.successes) - 10} more")
        
        if self.warnings:
            print(f"\n⚠️  Warnings ({len(self.warnings)}):")
            for warning in self.warnings:
                print(f"   {warning}")
        
        if self.errors:
            print(f"\n❌ Errors ({len(self.errors)}):")
            for error in self.errors:
                print(f"   {error}")
        
        print("\n" + "="*60)
        
        if not self.errors:
            print("✅ Project structure is valid and ready!")
            print("\n📝 Next steps:")
            print("1. Copy .env.example to .env and add your API keys")
            print("2. Install dependencies: pip install -r backend/requirements.txt")
            print("3. Run locally: ./run_local.sh (Unix) or run_local.bat (Windows)")
            print("4. Open browser to http://localhost:8000")
            return True
        else:
            print("❌ There are errors that need to be fixed before running")
            return False
    
    def run(self):
        """Run all verification checks"""
        print("\n🚀 Navigate the Slip - Integration Verification")
        print("="*60)
        
        self.check_directory_structure()
        self.check_backend_files()
        self.check_frontend_files()
        self.check_root_files()
        self.check_python_imports()
        self.check_environment_setup()
        self.check_frontend_api_config()
        self.check_dependencies()
        
        return self.print_summary()

if __name__ == "__main__":
    verifier = IntegrationVerifier()
    success = verifier.run()
    sys.exit(0 if success else 1)
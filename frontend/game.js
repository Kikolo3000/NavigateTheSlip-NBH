class NavigateTheSlipGame {
    constructor() {
        this.sessionId = null;
        this.currentPhase = 'intro';
        this.images = [];
        this.correctAnswer = null;
        this.gameState = 'idle';
        this.pollingInterval = null;
    this.currentRoom = 1;
    this.topic = '';
        this.loadingMessages = [
            "Establishing neural link...",
            "Scanning digital consciousness patterns...",
            "Analyzing thought-form structures...",
            "Detecting anomalous neural signatures...",
            "Calibrating Echo detection protocols...",
            "Slip environment stabilizing...",
            "Preparing mind-scan visualization..."
        ];
        this.messageIndex = 0;

        this.initializeEventListeners();
    }

    initializeEventListeners() {
        // Introduction screen
        document.getElementById('begin-btn').addEventListener('click', () => {
            this.showScreen('title-screen');
        });

        // Title screen
        document.getElementById('start-game-btn').addEventListener('click', () => {
            this.showScreen('game-screen');
            this.showPhase('topic-phase');
            // Always show rules dialog when entering game from title
            this.showRulesModal();
        });

        // Game controls
        document.getElementById('submit-topic-btn').addEventListener('click', () => {
            this.handleTopicSubmission();
        });

        document.getElementById('topic-input').addEventListener('keypress', (e) => {
            if (e.key === 'Enter') {
                this.handleTopicSubmission();
            }
        });

        // Result phase buttons
        document.getElementById('play-again-btn').addEventListener('click', () => {
            // If we are mid progression (after success and before final room complete)
            if (this.gameState === 'complete' && this.currentRoom > 1 && this.currentRoom <= 3 && this.topic) {
                // Clear result phase and go to topic phase for next room
                this.showPhase('topic-phase');
                this.updateGameStatus(`Room ${this.currentRoom}: Awaiting new topic`);
                document.getElementById('topic-input').focus();
                return;
            }
            this.resetGame();
        });

        document.getElementById('return-title-btn').addEventListener('click', () => {
            this.showScreen('title-screen');
            this.resetGame();
        });

        // Victory screen
        document.getElementById('continue-mission-btn').addEventListener('click', () => {
            this.showScreen('game-screen');
            this.showPhase('topic-phase');
            this.resetGame();
        });

        // Rules modal
        document.querySelector('.close-btn').addEventListener('click', () => {
            this.hideRulesModal();
        });

        const closeRulesBtn = document.getElementById('close-rules-btn');
        if (closeRulesBtn) {
            closeRulesBtn.addEventListener('click', () => this.hideRulesModal());
        }


        document.getElementById('rules-modal').addEventListener('click', (e) => {
            if (e.target === document.getElementById('rules-modal')) {
                this.hideRulesModal();
            }
        });

        // Escape key to close modal
        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape') {
                this.hideRulesModal();
            }
        });
    }

    showScreen(screenId) {
        // Hide all screens
        document.querySelectorAll('.screen').forEach(screen => {
            screen.classList.remove('active');
        });

        // Show target screen
        document.getElementById(screenId).classList.add('active');
        this.currentPhase = screenId;

        // Play blast when title screen first appears
        if (screenId === 'title-screen') {
            this.playBlastOnce();
        }
    }

    showPhase(phaseId) {
        // Hide all phases
        document.querySelectorAll('.game-phase').forEach(phase => {
            phase.classList.add('hidden');
        });

        // Show target phase
        document.getElementById(phaseId).classList.remove('hidden');
    }

    showRulesModal() {
        document.getElementById('rules-modal').style.display = 'flex';
    }

    hideRulesModal() {
        document.getElementById('rules-modal').style.display = 'none';
    }

    async handleTopicSubmission() {
        const topicInput = document.getElementById('topic-input');
        const topic = topicInput.value.trim();

        if (!topic) {
            this.showError('Please enter a topic for the Slip environment.');
            return;
        }

        if (topic.length < 3) {
            this.showError('Topic must be at least 3 characters long.');
            return;
        }

        document.getElementById('submit-topic-btn').disabled = true;

        try {
            await this.submitTopic(topic);
        } catch (error) {
            console.error('Error submitting topic:', error);
            this.showError('Failed to initialize Slip. Please try again.');
            document.getElementById('submit-topic-btn').disabled = false;
        }
    }

    async startGame() {
        this.gameState = 'initializing';
        this.updateGameStatus('Initializing new session...');

        try {
            const response = await fetch('/api/game/start', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({})
            });

            if (!response.ok) {
                const errorData = await response.json();
                console.error('Start game error:', errorData);
                throw new Error('Failed to start game session');
            }

            const data = await response.json();
            this.sessionId = data.session_id;
            document.getElementById('session-id').textContent = this.sessionId;
            this.updateGameStatus('Session initialized');

            return data;
        } catch (error) {
            console.error('Error starting game:', error);
            this.showError('Failed to establish connection to Slip network.');
            throw error;
        }
    }

    async submitTopic(topic) {
        try {
            // Start game session if not already started
            if (!this.sessionId) {
                await this.startGame();
            }
            this.topic = topic;

            this.gameState = 'generating';
            this.showLoading();

            const response = await fetch('/api/game/submit-topic', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    session_id: this.sessionId,
                    topic: topic
                })
            });

            if (!response.ok) {
                throw new Error('Failed to submit topic');
            }

            const data = await response.json();
            this.updateGameStatus('Generating Slip environment...');
            // Reset room if coming from success progression
            const roomInfoEl = document.getElementById('room-info');
            if (roomInfoEl) {
                roomInfoEl.textContent = `Room ${this.currentRoom}: Generating images...`;
            }

            // Start polling for images
            this.pollForImages();

        } catch (error) {
            console.error('Error submitting topic:', error);
            this.showError('Failed to configure Slip environment.');
            throw error;
        }
    }

    pollForImages() {
        this.updateGameStatus('Analyzing consciousness patterns...');

        this.pollingInterval = setInterval(async () => {
            try {
                const response = await fetch(`/api/game/status/${this.sessionId}`);
                if (!response.ok) throw new Error('Failed to check game status');
                const data = await response.json();

                const status = data.status; // backend enum values

                if (status === 'generating_images') {
                    // Still working; optionally update a spinner
                    return; // wait for next tick
                }

                if (status === 'ready_for_display' || status === 'waiting_for_guess') {
                    // Images should be available now
                    const imgResp = await fetch(`/api/game/images/${this.sessionId}`);
                    if (!imgResp.ok) {
                        // If 400 (not ready) keep polling, else abort
                        if (imgResp.status >= 500) {
                            throw new Error('Failed to retrieve images');
                        }
                        return;
                    }
                    const imagesData = await imgResp.json();

                    clearInterval(this.pollingInterval);
                    this.pollingInterval = null;

                    this.images = imagesData.images || [];
                    // Do NOT expose spy position to UI state yet; backend keeps it hidden in this response
                    this.displayImages(this.images);
                    return;
                }

                if (status === 'game_failed') {
                    clearInterval(this.pollingInterval);
                    this.pollingInterval = null;
                    this.showError(data.message || 'Generation failed.');
                    this.gameState = 'idle';
                    return;
                }
            } catch (error) {
                console.error('Error polling for images:', error);
                clearInterval(this.pollingInterval);
                this.pollingInterval = null;
                this.showError('Lost connection to Slip network.');
            }
        }, 2000);
    }

    displayImages(images) {
        this.gameState = 'selection';
    this.updateGameStatus('Reconstructing illustration sequence...');
        this.showPhase('image-phase');
        // Topic reminder and room info
        const topicEl = document.getElementById('topic-reminder');
        if (topicEl && this.topic) {
            topicEl.textContent = `Topic: ${this.topic}`;
            topicEl.classList.remove('hidden');
        }
        const roomTitleEl = document.getElementById('room-title');
        if (roomTitleEl) {
            roomTitleEl.textContent = `Room ${this.currentRoom}`;
        }
        const chainReminder = document.getElementById('chain-reminder');
        if (chainReminder) chainReminder.classList.remove('hidden');
        const progressEl = document.getElementById('reveal-progress');
        const finalHintEl = document.getElementById('final-selection-hint');

    const imageGrid = document.getElementById('image-grid');
        imageGrid.innerHTML = '';
    // Apply grid layout class based on count
    imageGrid.classList.remove('grid-room-4','grid-room-5','grid-room-6');
    if (images.length === 4) imageGrid.classList.add('grid-room-4');
    else if (images.length === 5) imageGrid.classList.add('grid-room-5');
    else if (images.length === 6) imageGrid.classList.add('grid-room-6');

        // Pre-create containers (hidden initially)
        const containers = images.map((image, index) => {
            const wrap = document.createElement('div');
            wrap.className = 'image-container';
            wrap.dataset.index = index;
            const img = document.createElement('img');
            const base64 = image.image_data || image.url || '';
            img.src = base64.startsWith('data:') ? base64 : `data:image/png;base64,${base64}`;
            img.alt = `Mind scan ${index + 1}`;
            img.className = 'scan-image';
            const lbl = document.createElement('div');
            lbl.className = 'image-label';
            lbl.textContent = `Participant ${index + 1}`;
            wrap.appendChild(img);
            wrap.appendChild(lbl);
            wrap.addEventListener('click', () => {
                if (this.gameState === 'selection') {
                    this.submitGuess(index + 1);
                }
            });
            imageGrid.appendChild(wrap);
            return wrap;
        });

        // Sequential reveal logic
        let revealIndex = 0;
        const total = containers.length;
        const revealNext = () => {
            if (revealIndex < total) {
                const c = containers[revealIndex];
                c.classList.add('revealed');
                if (progressEl) {
                    progressEl.textContent = `Revealing ${revealIndex + 1}/${total}...`;
                }
                revealIndex += 1;
                setTimeout(revealNext, 1300); // smoother, slower reveal for glow animation
            } else {
                if (progressEl) progressEl.classList.add('hidden');
                if (finalHintEl) finalHintEl.classList.remove('hidden');
                this.updateGameStatus('All illustrations ready - identify the spy');
            }
        };
        setTimeout(revealNext, 400); // initial slight delay before first
    }

    async submitGuess(playerNumber) {
        if (this.gameState !== 'selection') {
            return;
        }

        this.gameState = 'processing';
        this.updateGameStatus('Analyzing selection...');

        // Disable all image selections
        document.querySelectorAll('.image-container').forEach(container => {
            container.style.pointerEvents = 'none';
            container.classList.add('disabled');
        });

        // Highlight selected image
        const selectedContainer = document.querySelector(`[data-index="${playerNumber - 1}"]`);
        if (selectedContainer) {
            selectedContainer.classList.add('selected');
        }

        try {
            const response = await fetch('/api/game/guess', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    session_id: this.sessionId,
                    guessed_player: playerNumber
                })
            });

            if (!response.ok) {
                throw new Error('Failed to submit guess');
            }

            const data = await response.json();
            // correct_guess boolean; spy_position for failure reveal
            setTimeout(() => {
                this.showResult(data.correct_guess, data.spy_position);
            }, 1500);

        } catch (error) {
            console.error('Error submitting guess:', error);
            this.showError('Failed to process your selection.');

            // Re-enable selections
            document.querySelectorAll('.image-container').forEach(container => {
                container.style.pointerEvents = 'auto';
                container.classList.remove('disabled');
            });
            this.gameState = 'selection';
        }
    }

    showResult(success, correctAnswer) {
        this.gameState = 'complete';
        this.showPhase('result-phase');
        const successBlock = document.getElementById('success-result');
        const failureBlock = document.getElementById('failure-result');
        const nextHint = document.getElementById('next-room-hint');
        if (successBlock && failureBlock) {
            if (success) {
                successBlock.classList.remove('hidden');
                failureBlock.classList.add('hidden');
                this.updateGameStatus('Mission successful');
                // Progression logic
                if (this.currentRoom < 3) {
                    this.currentRoom += 1;
                    this.applyProgressBackground();
                    if (nextHint) {
                        nextHint.textContent = `Prepare for Room ${this.currentRoom}. More consciousnesses incoming.`;
                        nextHint.classList.remove('hidden');
                    }
                    // Change play again button label to continue
                    const playBtn = document.getElementById('play-again-btn');
                    if (playBtn) playBtn.textContent = 'Proceed to Next Room';
                } else {
                    // Final victory -> show victory screen soon
                    this.applyProgressBackground(true);
                    setTimeout(() => {
                        this.showScreen('victory-screen');
                        document.getElementById('echoes-defeated').textContent = '3';
                        this.launchConfetti();
                    }, 1800);
                }
            } else {
                failureBlock.classList.remove('hidden');
                successBlock.classList.add('hidden');
                if (correctAnswer) {
                    document.getElementById('correct-answer').textContent = `Consciousness ${correctAnswer}`;
                }
                this.updateGameStatus('Mission failed');
                const playBtn = document.getElementById('play-again-btn');
                if (playBtn) playBtn.textContent = 'Restart Mission';
                this.currentRoom = 1; // reset progression on failure
                this.resetProgressBackground();
            }
        }
    }

    showLoading() {
        this.showPhase('loading-phase');
        this.messageIndex = 0;

        // Cycle through loading messages
        const messageElement = document.getElementById('loading-message');
        const cycleMessages = () => {
            if (this.gameState === 'generating') {
                messageElement.textContent = this.loadingMessages[this.messageIndex];
                this.messageIndex = (this.messageIndex + 1) % this.loadingMessages.length;
                setTimeout(cycleMessages, 2000);
            }
        };

        cycleMessages();
    }

    showError(message) {
        // Create error notification
        const errorDiv = document.createElement('div');
        errorDiv.className = 'error-notification';
        errorDiv.innerHTML = `
            <div class="error-content">
                <span class="error-icon">⚠</span>
                <span class="error-message">${message}</span>
                <button class="error-close">&times;</button>
            </div>
        `;

        // Add to page
        document.body.appendChild(errorDiv);

        // Auto-remove after 5 seconds
        setTimeout(() => {
            if (errorDiv.parentNode) {
                errorDiv.parentNode.removeChild(errorDiv);
            }
        }, 5000);

        // Add click handler for close button
        errorDiv.querySelector('.error-close').addEventListener('click', () => {
            if (errorDiv.parentNode) {
                errorDiv.parentNode.removeChild(errorDiv);
            }
        });

        // Show error with animation
        setTimeout(() => {
            errorDiv.classList.add('show');
        }, 100);
    }

    updateGameStatus(status) {
        const statusElement = document.getElementById('game-status');
        if (statusElement) {
            statusElement.textContent = status;
        }
    }

    resetGame() {
        // Clear polling interval if running
        if (this.pollingInterval) {
            clearInterval(this.pollingInterval);
            this.pollingInterval = null;
        }

        // Reset game state
    this.sessionId = null;
        this.gameState = 'idle';
        this.images = [];
        this.correctAnswer = null;
        this.messageIndex = 0;
    this.currentRoom = 1;
    this.topic = '';

        // Reset UI elements
        document.getElementById('topic-input').value = '';
        document.getElementById('submit-topic-btn').disabled = false;
        document.getElementById('session-id').textContent = '--';
    document.getElementById('image-grid').innerHTML = '';
    const topicEl = document.getElementById('topic-reminder');
    if (topicEl) topicEl.classList.add('hidden');
    const nextHint = document.getElementById('next-room-hint');
    if (nextHint) { nextHint.classList.add('hidden'); nextHint.textContent=''; }
    const playBtn = document.getElementById('play-again-btn');
    if (playBtn) playBtn.textContent = 'Navigate Another Slip';

        // Reset to topic phase
        this.showPhase('topic-phase');
        this.updateGameStatus('Ready for new mission');
        this.resetProgressBackground();
    }

    applyProgressBackground(final=false) {
        const body = document.body;
        body.classList.remove('progress-2','progress-3','pulse-alert');
        if (this.currentRoom === 2) {
            body.classList.add('progress-2');
        } else if (this.currentRoom === 3) {
            body.classList.add('progress-3');
            if (final) body.classList.add('pulse-alert');
        }
    }

    resetProgressBackground() {
        document.body.classList.remove('progress-2','progress-3','pulse-alert');
    }

    initAudioIfNeeded() {
        if (this._audioInitialized) return;
        const bg = document.getElementById('bg-audio');
        if (bg) {
            const play = () => {
                bg.volume = 0.25;
                bg.play().catch(()=>{});
                this._audioInitialized = true;
                document.removeEventListener('click', play);
                document.removeEventListener('keydown', play);
            };
            document.addEventListener('click', play);
            document.addEventListener('keydown', play);
        }
    }

    playBlastOnce() {
        if (this._blastPlayed) return;
        const blast = document.getElementById('blast-audio');
        if (blast) {
            blast.currentTime = 0;
            blast.volume = 0.6;
            blast.play().catch(()=>{});
            this._blastPlayed = true;
        }
    }

    launchConfetti() {
        // Prevent duplicate containers
        let container = document.querySelector('.confetti-container');
        if (!container) {
            container = document.createElement('div');
            container.className = 'confetti-container';
            document.body.appendChild(container);
        } else {
            container.innerHTML = '';
        }

        const colors = ['#ff00ff', '#00ffff', '#ffffff', '#ffbf00', '#ff4081'];
        const pieces = 120;
        for (let i = 0; i < pieces; i++) {
            const piece = document.createElement('div');
            piece.className = 'confetti-piece';
            const size = Math.random() * 8 + 6; // 6-14px
            piece.style.width = size + 'px';
            piece.style.height = (size * 1.3) + 'px';
            piece.style.left = (Math.random() * 100) + 'vw';
            piece.style.animationDuration = (Math.random() * 3 + 4) + 's';
            piece.style.animationDelay = (Math.random() * 0.8) + 's';
            piece.style.background = colors[Math.floor(Math.random()*colors.length)];
            piece.style.transform = `rotate(${Math.random()*360}deg)`;
            piece.style.animationTimingFunction = 'cubic-bezier(.25,.7,.5,1)';
            container.appendChild(piece);
        }

        // Cleanup after longest animation
        setTimeout(() => {
            if (container && container.parentNode) container.parentNode.removeChild(container);
        }, 8000);
    }
}

// Initialize the game when the DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    window.game = new NavigateTheSlipGame();
    // Prepare background audio (user interaction required to actually start)
    window.game.initAudioIfNeeded();

    // Add some visual flair
    const glitchElements = document.querySelectorAll('.glitch');
    glitchElements.forEach(element => {
        setInterval(() => {
            if (Math.random() < 0.1) {
                element.style.textShadow = '2px 0 #ff0000, -2px 0 #00ffff';
                setTimeout(() => {
                    element.style.textShadow = '';
                }, 100);
            }
        }, 2000);
    });

    // Add particle effect to background
    createParticleEffect();
});

// Particle effect for sci-fi ambiance
function createParticleEffect() {
    const particleCount = 50;
    const particles = [];

    for (let i = 0; i < particleCount; i++) {
        const particle = document.createElement('div');
        particle.className = 'particle';
        particle.style.cssText = `
            position: fixed;
            width: 2px;
            height: 2px;
            background: rgba(0, 255, 255, 0.3);
            pointer-events: none;
            z-index: 1;
            border-radius: 50%;
        `;

        document.body.appendChild(particle);
        particles.push({
            element: particle,
            x: Math.random() * window.innerWidth,
            y: Math.random() * window.innerHeight,
            vx: (Math.random() - 0.5) * 0.5,
            vy: (Math.random() - 0.5) * 0.5
        });
    }

    function animateParticles() {
        particles.forEach(particle => {
            particle.x += particle.vx;
            particle.y += particle.vy;

            if (particle.x < 0 || particle.x > window.innerWidth) particle.vx *= -1;
            if (particle.y < 0 || particle.y > window.innerHeight) particle.vy *= -1;

            particle.element.style.left = particle.x + 'px';
            particle.element.style.top = particle.y + 'px';
        });

        requestAnimationFrame(animateParticles);
    }

    animateParticles();
}

// Handle window resize
window.addEventListener('resize', () => {
    // Update particle positions on resize
    const particles = document.querySelectorAll('.particle');
    particles.forEach(particle => {
        const x = Math.random() * window.innerWidth;
        const y = Math.random() * window.innerHeight;
        particle.style.left = x + 'px';
        particle.style.top = y + 'px';
    });
});

// Export for potential module use
if (typeof module !== 'undefined' && module.exports) {
    module.exports = NavigateTheSlipGame;
}
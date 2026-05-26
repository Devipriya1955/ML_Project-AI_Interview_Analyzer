// Authentication JavaScript
document.addEventListener('DOMContentLoaded', () => {
    initParticles();
    initScrollTop();
});

// Particle animation
function initParticles() {
    const particlesContainer = document.getElementById('particles');
    if (!particlesContainer) return;
    
    for (let i = 0; i < 50; i++) {
        createParticle(particlesContainer);
    }
}

function createParticle(container) {
    const particle = document.createElement('div');
    particle.className = 'particle';
    
    // Random position
    particle.style.left = Math.random() * 100 + '%';
    particle.style.bottom = '-10px';
    
    // Random animation
    particle.style.animationDelay = Math.random() * 20 + 's';
    particle.style.animationDuration = (15 + Math.random() * 10) + 's';
    
    // Random size
    const size = 2 + Math.random() * 4;
    particle.style.width = size + 'px';
    particle.style.height = size + 'px';
    
    container.appendChild(particle);
    
    // Remove particle after animation
    setTimeout(() => {
        if (particle.parentNode) {
            particle.parentNode.removeChild(particle);
        }
        createParticle(container); // Create new particle
    }, 25000);
}

// Form validation
function validateEmail(email) {
    const re = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    return re.test(email);
}

function validateUsername(username) {
    const re = /^[a-zA-Z0-9_]{3,30}$/;
    return re.test(username);
}

// Password strength checker
function checkPasswordStrength(password) {
    let strength = 0;
    
    if (password.length >= 8) strength++;
    if (password.length >= 12) strength++;
    if (/[a-z]/.test(password) && /[A-Z]/.test(password)) strength++;
    if (/[0-9]/.test(password)) strength++;
    if (/[^a-zA-Z0-9]/.test(password)) strength++;
    
    return strength;
}

// Add password strength indicator
document.addEventListener('DOMContentLoaded', () => {
    const passwordInput = document.getElementById('signup_password');
    if (passwordInput) {
        passwordInput.addEventListener('input', function() {
            const strength = checkPasswordStrength(this.value);
            updatePasswordStrength(strength);
        });
    }
});

function updatePasswordStrength(strength) {
    const strengthBar = document.getElementById('passwordStrength') || createPasswordStrengthIndicator();
    
    const strengthLevels = [
        { width: '20%', color: '#ff4444', text: 'Very Weak' },
        { width: '40%', color: '#ff8800', text: 'Weak' },
        { width: '60%', color: '#ffcc00', text: 'Fair' },
        { width: '80%', color: '#88cc00', text: 'Good' },
        { width: '100%', color: '#00cc00', text: 'Strong' }
    ];
    
    const level = strengthLevels[Math.min(strength, 4)];
    strengthBar.style.width = level.width;
    strengthBar.style.backgroundColor = level.color;
    strengthBar.textContent = level.text;
}

function createPasswordStrengthIndicator() {
    const container = document.getElementById('signup_password').parentNode;
    const indicator = document.createElement('div');
    indicator.id = 'passwordStrength';
    indicator.style.cssText = `
        height: 4px;
        background: #00cc00;
        border-radius: 2px;
        margin-top: 0.5rem;
        transition: all 0.3s ease;
        font-size: 0.7rem;
        color: #666;
        text-align: center;
        line-height: 1;
    `;
    container.appendChild(indicator);
    return indicator;
}

// Scroll to Top functionality
function initScrollTop() {
    const scrollTopBtn = document.getElementById('scrollTopBtn');
    if (!scrollTopBtn) return;

    window.addEventListener('scroll', () => {
        if (window.scrollY > 300) {
            scrollTopBtn.classList.add('show');
        } else {
            scrollTopBtn.classList.remove('show');
        }
    });

    scrollTopBtn.addEventListener('click', () => {
        window.scrollTo({
            top: 0,
            behavior: 'smooth'
        });
    });
}

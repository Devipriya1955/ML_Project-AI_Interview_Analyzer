// Layout JavaScript for Dashboard
document.addEventListener('DOMContentLoaded', () => {
    initSidebar();
    initThemeToggle();
    initNotifications();
    initScrollTop();
});

// Sidebar functionality
function initSidebar() {
    const sidebarToggle = document.getElementById('sidebarToggle');
    const mobileSidebarToggle = document.getElementById('mobileSidebarToggle');
    const sidebar = document.getElementById('sidebar');
    
    if (sidebarToggle) {
        sidebarToggle.addEventListener('click', () => {
            sidebar.classList.toggle('collapsed');
            updateMainContentMargin();
        });
    }
    
    if (mobileSidebarToggle) {
        mobileSidebarToggle.addEventListener('click', () => {
            sidebar.classList.toggle('mobile-open');
        });
    }
    
    // Close mobile sidebar when clicking outside
    document.addEventListener('click', (e) => {
        if (window.innerWidth <= 768 && 
            !sidebar.contains(e.target) && 
            !mobileSidebarToggle.contains(e.target)) {
            sidebar.classList.remove('mobile-open');
        }
    });
    
    // Handle window resize
    window.addEventListener('resize', () => {
        if (window.innerWidth > 768) {
            sidebar.classList.remove('mobile-open');
        }
        updateMainContentMargin();
    });
    
    updateMainContentMargin();
}

function updateMainContentMargin() {
    const sidebar = document.getElementById('sidebar');
    const mainContent = document.querySelector('.main-content');
    
    if (sidebar && mainContent) {
        if (window.innerWidth > 768) {
            const sidebarWidth = sidebar.classList.contains('collapsed') ? 80 : 280;
            mainContent.style.marginLeft = sidebarWidth + 'px';
        } else {
            mainContent.style.marginLeft = '0';
        }
    }
}

// Theme toggle
function initThemeToggle() {
    const themeToggle = document.getElementById('themeToggle');
    const body = document.body;
    
    // Load saved theme
    const savedTheme = localStorage.getItem('theme') || 'dark';
    body.setAttribute('data-theme', savedTheme);
    updateThemeIcon(savedTheme);
    
    if (themeToggle) {
        themeToggle.addEventListener('click', () => {
            const currentTheme = body.getAttribute('data-theme');
            const newTheme = currentTheme === 'dark' ? 'light' : 'dark';
            
            body.setAttribute('data-theme', newTheme);
            localStorage.setItem('theme', newTheme);
            updateThemeIcon(newTheme);
        });
    }
}

function updateThemeIcon(theme) {
    const themeIcon = document.querySelector('.theme-icon');
    if (themeIcon) {
        themeIcon.textContent = theme === 'dark' ? '🌙' : '☀️';
    }
}

// Notifications
function initNotifications() {
    const notificationBtn = document.querySelector('.notification-btn');
    const notificationBadge = document.querySelector('.notification-badge');
    
    if (notificationBtn) {
        notificationBtn.addEventListener('click', () => {
            // Toggle notification dropdown
            showNotificationDropdown();
            
            // Clear badge when opened
            if (notificationBadge) {
                notificationBadge.style.display = 'none';
            }
        });
    }
}

function showNotificationDropdown() {
    // Create notification dropdown if it doesn't exist
    let dropdown = document.querySelector('.notification-dropdown');
    
    if (!dropdown) {
        dropdown = document.createElement('div');
        dropdown.className = 'notification-dropdown';
        dropdown.innerHTML = `
            <div class="notification-header">
                <h3>Notifications</h3>
                <button class="mark-all-read">Mark all as read</button>
            </div>
            <div class="notification-list">
                <div class="notification-item unread">
                    <div class="notification-icon">📊</div>
                    <div class="notification-content">
                        <div class="notification-title">Analysis Complete</div>
                        <div class="notification-text">Your interview analysis is ready to view</div>
                        <div class="notification-time">2 minutes ago</div>
                    </div>
                </div>
                <div class="notification-item unread">
                    <div class="notification-icon">🎯</div>
                    <div class="notification-content">
                        <div class="notification-title">New Goal Achieved</div>
                        <div class="notification-text">You've completed 5 interview analyses</div>
                        <div class="notification-time">1 hour ago</div>
                    </div>
                </div>
                <div class="notification-item unread">
                    <div class="notification-icon">💡</div>
                    <div class="notification-content">
                        <div class="notification-title">Tip of the Day</div>
                        <div class="notification-text">Practice maintaining eye contact during interviews</div>
                        <div class="notification-time">3 hours ago</div>
                    </div>
                </div>
            </div>
        `;
        
        document.body.appendChild(dropdown);
        
        // Close dropdown when clicking outside
        setTimeout(() => {
            document.addEventListener('click', closeNotificationDropdown);
        }, 100);
    }
    
    dropdown.classList.toggle('show');
}

function closeNotificationDropdown(e) {
    const dropdown = document.querySelector('.notification-dropdown');
    const notificationBtn = document.querySelector('.notification-btn');
    
    if (dropdown && !dropdown.contains(e.target) && !notificationBtn.contains(e.target)) {
        dropdown.classList.remove('show');
        document.removeEventListener('click', closeNotificationDropdown);
    }
}

// Active navigation highlighting
function updateActiveNav() {
    const currentPath = window.location.pathname;
    const navLinks = document.querySelectorAll('.nav-link');
    
    navLinks.forEach(link => {
        const href = link.getAttribute('href');
        if (href === currentPath || 
            (href === '/dashboard' && currentPath === '/')) {
            link.classList.add('active');
        } else {
            link.classList.remove('active');
        }
    });
}

// Initialize active nav on load
updateActiveNav();

// Update active nav on navigation
document.addEventListener('DOMContentLoaded', () => {
    const observer = new MutationObserver(() => {
        updateActiveNav();
    });
    
    observer.observe(document.body, {
        childList: true,
        subtree: true
    });
});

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

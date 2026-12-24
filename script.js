// Performance utilities
function throttle(func, limit) {
    let inThrottle;
    return function(...args) {
        if (!inThrottle) {
            func.apply(this, args);
            inThrottle = true;
            setTimeout(() => inThrottle = false, limit);
        }
    };
}

// Texts and announcement come from content.js, which scripts/build_site.py writes.
const LANGUAGES = ['pl', 'en', 'uk', 'ru', 'it'];

function siteStorage() {
    try {
        return window.localStorage;
    } catch (error) {
        return null; // blocked by the browser
    }
}

function currentLanguage(storage) {
    try {
        const saved = storage.getItem('selectedLanguage');
        return LANGUAGES.includes(saved) ? saved : 'pl';
    } catch (error) {
        return 'pl';
    }
}

// Today's date in Warsaw as YYYY-MM-DD, also for a visitor in another time zone
function warsawToday(now) {
    const parts = new Intl.DateTimeFormat('en-GB', {
        timeZone: 'Europe/Warsaw', year: 'numeric', month: '2-digit', day: '2-digit'
    }).formatToParts(now);
    const part = type => parts.find(p => p.type === type).value;
    return `${part('year')}-${part('month')}-${part('day')}`;
}

// hideAfter is the last day on which something shows; empty means always
function isVisible(hideAfter, today) {
    return !hideAfter || today <= hideAfter;
}

function visiblePosts(posts, today) {
    return posts.filter(post => isVisible(post.hide_after, today)).slice(0, 3);
}

function siteText(language, key) {
    return window.translations[language][key];
}

function formatDate(isoDate, language) {
    return new Intl.DateTimeFormat(siteText(language, 'latest-date-locale'), {
        day: 'numeric', month: 'long', year: 'numeric', timeZone: 'UTC'
    }).format(new Date(isoDate));
}

// Language switching. Other parts listen for 'sitelanguage' to redraw themselves.
function switchLanguage(language) {
    const texts = window.translations[language];

    document.querySelectorAll('[data-key]').forEach(element => {
        const key = element.getAttribute('data-key');
        if (key in texts) element.textContent = texts[key];
    });
    document.querySelectorAll('[data-key-alt]').forEach(element => {
        const key = element.getAttribute('data-key-alt');
        if (key in texts) element.alt = texts[key];
    });

    document.documentElement.lang = language;
    showAnnouncement(language);

    try {
        siteStorage().setItem('selectedLanguage', language);
    } catch (error) {
        // Storage blocked or full: the choice lasts for this page only
    }
    document.dispatchEvent(new CustomEvent('sitelanguage', { detail: language }));
}

// The parish announcement replaces the default welcome while it is on and not expired
function showAnnouncement(language) {
    const box = document.getElementById('announcement-text');
    const news = window.announcement;
    if (!box || !news || !isVisible(news.hide_after, warsawToday(new Date()))) return;
    box.innerHTML = news.html[language];
}

// Initialize language
document.addEventListener('DOMContentLoaded', function() {
    const languageSelect = document.getElementById('language-select');
    const language = currentLanguage(siteStorage());

    languageSelect.value = language;
    switchLanguage(language);

    languageSelect.addEventListener('change', function() {
        switchLanguage(this.value);
    });
});

// Smooth scrolling for navigation links
document.addEventListener('DOMContentLoaded', function() {
    const navLinks = document.querySelectorAll('a[href^="#"]');
    
    navLinks.forEach(link => {
        link.addEventListener('click', function(e) {
            e.preventDefault();
            
            const targetId = this.getAttribute('href').substring(1);
            const targetElement = document.getElementById(targetId);
            
            if (targetElement) {
                const headerHeight = document.querySelector('.header').offsetHeight;
                const targetPosition = targetElement.offsetTop - headerHeight;
                
                window.scrollTo({
                    top: targetPosition,
                    behavior: 'smooth'
                });
            }
        });
    });
});

// Header background change on scroll (throttled for performance)
const headerScrollHandler = throttle(function() {
    const header = document.querySelector('.header');
    if (window.scrollY > 50) {
        header.style.background = 'linear-gradient(135deg, rgba(30, 58, 138, 0.95), rgba(59, 130, 246, 0.95))';
        header.style.backdropFilter = 'blur(10px)';
    } else {
        header.style.background = 'linear-gradient(135deg, var(--primary-blue), var(--light-blue))';
        header.style.backdropFilter = 'none';
    }
}, 100);

window.addEventListener('scroll', headerScrollHandler);

// Mobile menu toggle
function toggleMobileMenu() {
    const navMenu = document.querySelector('.nav-menu');
    const menuToggle = document.querySelector('.mobile-menu-toggle');
    
    navMenu.classList.toggle('active');
    menuToggle.classList.toggle('active');
}

// Close mobile menu when clicking on a nav link
document.addEventListener('DOMContentLoaded', function() {
    const navLinks = document.querySelectorAll('.nav-menu a');
    const navMenu = document.querySelector('.nav-menu');
    const menuToggle = document.querySelector('.mobile-menu-toggle');
    
    navLinks.forEach(link => {
        link.addEventListener('click', function() {
            navMenu.classList.remove('active');
            menuToggle.classList.remove('active');
        });
    });
    
    // Close mobile menu when clicking outside
    document.addEventListener('click', function(event) {
        const isClickInsideNav = document.querySelector('.navigation').contains(event.target);
        if (!isClickInsideNav && navMenu.classList.contains('active')) {
            navMenu.classList.remove('active');
            menuToggle.classList.remove('active');
        }
    });
});

// Animation on scroll (simple fade-in effect)
function animateOnScroll() {
    const elements = document.querySelectorAll('.service-card, .contact-item');

    elements.forEach(element => {
        const elementTop = element.getBoundingClientRect().top;
        const elementVisible = 150;

        if (elementTop < window.innerHeight - elementVisible) {
            element.style.opacity = '1';
            element.style.transform = 'translateY(0)';
        }
    });
}

// Throttled scroll animation handler
const throttledAnimateOnScroll = throttle(animateOnScroll, 100);

// Initialize animations
document.addEventListener('DOMContentLoaded', function() {
    const elements = document.querySelectorAll('.service-card, .contact-item');

    elements.forEach(element => {
        element.style.opacity = '0';
        element.style.transform = 'translateY(20px)';
        element.style.transition = 'opacity 0.6s ease, transform 0.6s ease';
    });

    animateOnScroll();
});

window.addEventListener('scroll', throttledAnimateOnScroll);

// Hero background gallery functionality
let currentImageIndex = 0;
let heroImages;
let indicators;
let galleryInterval = null;
let isGalleryVisible = true;

function showImage(index) {
    if (!heroImages || !indicators) return;

    // Hide all images
    heroImages.forEach(img => img.classList.remove('active'));
    indicators.forEach(indicator => indicator.classList.remove('active'));

    // Show selected image
    if (heroImages[index]) {
        heroImages[index].classList.add('active');
        indicators[index].classList.add('active');
        currentImageIndex = index;
    }
}

function changeImage(direction) {
    if (!heroImages) return;
    const totalImages = heroImages.length;
    let newIndex = currentImageIndex + direction;

    if (newIndex >= totalImages) {
        newIndex = 0;
    } else if (newIndex < 0) {
        newIndex = totalImages - 1;
    }

    showImage(newIndex);
}

function currentImage(index) {
    showImage(index - 1); // Convert to 0-based index
}

// Auto-play gallery control
function autoPlayGallery() {
    if (isGalleryVisible) {
        changeImage(1);
    }
}

function startGalleryAutoPlay() {
    if (!galleryInterval) {
        galleryInterval = setInterval(autoPlayGallery, 5000);
    }
}

function stopGalleryAutoPlay() {
    if (galleryInterval) {
        clearInterval(galleryInterval);
        galleryInterval = null;
    }
}

// Initialize gallery when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    // Initialize hero background pictures (using picture elements now)
    heroImages = document.querySelectorAll('.hero-bg-picture');
    indicators = document.querySelectorAll('.indicator');

    // Initialize first image
    showImage(0);

    // Set up Intersection Observer to pause autoplay when not visible
    const heroSection = document.querySelector('.hero');
    if (heroSection && 'IntersectionObserver' in window) {
        const observer = new IntersectionObserver((entries) => {
            entries.forEach(entry => {
                isGalleryVisible = entry.isIntersecting;
                if (entry.isIntersecting) {
                    startGalleryAutoPlay();
                } else {
                    stopGalleryAutoPlay();
                }
            });
        }, { threshold: 0.1 });

        observer.observe(heroSection);
    } else {
        // Fallback: just start autoplay without visibility detection
        startGalleryAutoPlay();
    }
});

// Facebook button functionality
document.addEventListener('DOMContentLoaded', function() {
    const facebookButton = document.querySelector('.facebook-button');
    if (facebookButton) {
        facebookButton.addEventListener('click', function() {
            window.open(this.dataset.outboundUrl, '_blank');
        });
    }
});

// Latest posts cards (homepage)
// Shows the 3 newest visible posts of posts/index.json in the chosen language.
// Hides the entire section if there are none or the fetch fails.
let latestPosts = [];

function postCard(post, language) {
    const text = post.t[language];
    const slug = encodeURIComponent(post.slug);
    return `
        <article class="post-card">
            <time class="post-card-date" datetime="${escapeHtml(post.date)}">${escapeHtml(formatDate(post.date, language))}</time>
            <h3 class="post-card-title">${escapeHtml(text.title)}</h3>
            <p class="post-card-summary">${escapeHtml(text.summary)}</p>
            <a class="post-card-link" href="post.html?slug=${slug}" data-track="select" data-track-type="post" data-track-id="${slug}">${escapeHtml(siteText(language, 'latest-read-more'))}</a>
        </article>
    `;
}

function showLatestPosts() {
    const section = document.getElementById('latest-posts');
    const grid = document.getElementById('latest-posts-grid');
    if (!section || !grid) return;
    const language = document.documentElement.lang;
    const posts = visiblePosts(latestPosts, warsawToday(new Date()));
    section.style.display = posts.length ? '' : 'none';
    grid.innerHTML = posts.map(post => postCard(post, language)).join('');
}

async function loadLatestPosts() {
    if (!document.getElementById('latest-posts-grid')) return;
    try {
        const response = await fetch('posts/index.json', { cache: 'no-cache' });
        if (!response.ok) throw new Error('posts/index.json: ' + response.status);
        latestPosts = await response.json();
    } catch (error) {
        console.error('loadLatestPosts:', error);
    }
    showLatestPosts();
    document.addEventListener('sitelanguage', showLatestPosts);
}

function escapeHtml(str) {
    return String(str)
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#39;');
}

document.addEventListener('DOMContentLoaded', loadLatestPosts);

// For scripts/test_browser.mjs
if (typeof module !== 'undefined') {
    module.exports = { currentLanguage, isVisible, visiblePosts, warsawToday };
}

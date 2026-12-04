document.addEventListener("DOMContentLoaded", function () {

    if (!("IntersectionObserver" in window)) return;

    if (window.matchMedia(
        "(prefers-reduced-motion: reduce)"
    ).matches) return;

    document.documentElement.classList.add("js-motion");

    const observer = new IntersectionObserver(entries => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                entry.target.classList.add("visible");
                observer.unobserve(entry.target);
            }
        });
    }, {threshold: 0.12});

    document.querySelectorAll(
        ".culture-card, .editorial-intro, .territory-section, .season-banner"
    ).forEach((element, index) => {

        element.classList.add("reveal");
        element.style.transitionDelay =
            `${(index % 3) * 120}ms`;

        observer.observe(element);
    });
});


document.addEventListener("DOMContentLoaded", function () {

    // Navigation elements
    const navToggle = document.getElementById("navToggle");
    const navLinks = document.getElementById("navLinks");

    // Check that navigation exists
    if (!navToggle || !navLinks) {
        return;
    }

    // Open and close mobile navigation
    navToggle.addEventListener("click", function () {

        const isOpen = navLinks.classList.toggle("active");

        navToggle.setAttribute(
            "aria-expanded",
            isOpen.toString()
        );

        navToggle.setAttribute(
            "aria-label",
            isOpen ? "Close navigation" : "Open navigation"
        );

        navToggle.textContent = isOpen ? "✕" : "☰";

    });


    // Close navigation after selecting a link
    const navigationItems = navLinks.querySelectorAll("a");

    navigationItems.forEach(function (link) {

        link.addEventListener("click", function () {

            navLinks.classList.remove("active");

            navToggle.setAttribute(
                "aria-expanded",
                "false"
            );

            navToggle.setAttribute(
                "aria-label",
                "Open navigation"
            );

            navToggle.textContent = "☰";

        });

    });


    // Close navigation when clicking outside it
    document.addEventListener("click", function (event) {

        const clickedInsideNavigation =
            navLinks.contains(event.target);

        const clickedToggle =
            navToggle.contains(event.target);

        if (!clickedInsideNavigation && !clickedToggle) {

            navLinks.classList.remove("active");

            navToggle.setAttribute(
                "aria-expanded",
                "false"
            );

            navToggle.setAttribute(
                "aria-label",
                "Open navigation"
            );

            navToggle.textContent = "☰";

        }

    });


    // Close navigation when returning to desktop width
    window.addEventListener("resize", function () {

        if (window.innerWidth > 650) {

            navLinks.classList.remove("active");

            navToggle.setAttribute(
                "aria-expanded",
                "false"
            );

            navToggle.textContent = "☰";

        }

    });

});

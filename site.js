(function () {
  const toggle = document.querySelector("[data-menu-toggle]");
  const mobileNav = document.querySelector("[data-mobile-nav]");
  const iconOpen = document.querySelector("[data-menu-icon-open]");
  const iconClose = document.querySelector("[data-menu-icon-close]");
  let mobileMenuOpen = false;

  if (toggle && mobileNav) {
    toggle.addEventListener("click", function () {
      mobileMenuOpen = mobileNav.classList.toggle("is-open");
      toggle.setAttribute("aria-expanded", String(mobileMenuOpen));
      toggle.setAttribute("aria-label", mobileMenuOpen ? "Lukk meny" : "Åpne meny");
      if (iconOpen && iconClose) {
        iconOpen.toggleAttribute("hidden", mobileMenuOpen);
        iconClose.toggleAttribute("hidden", !mobileMenuOpen);
      }
    });
  }

  document.querySelectorAll("[data-scroll-top]").forEach(function (button) {
    button.addEventListener("click", function () {
      window.scrollTo({ top: 0, behavior: "smooth" });
    });
  });

  // Netlify leverer sidene uten .html (/tjenester), lokalt heter de tjenester.html.
  // Sammenlign derfor sidenavnet uten endelse, ellers blir ingen menylenke markert.
  function pageName(path) {
    const last = path.split("#")[0].split("?")[0].replace(/\/+$/, "").split("/").pop() || "index";
    return last.replace(/\.html$/, "") || "index";
  }

  const currentPage = pageName(window.location.pathname);

  document.querySelectorAll("[data-nav-link]").forEach(function (link) {
    if (pageName(link.getAttribute("href") || "") === currentPage) {
      link.classList.add("is-active");
      link.setAttribute("aria-current", "page");
    }
  });
})();

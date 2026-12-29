document.addEventListener("DOMContentLoaded", () => {
    const badges = document.querySelectorAll(".techno-badge, .equipe-contact");

    badges.forEach(badge => new bootstrap.Popover(badge, {
        trigger: "click",
        placement: "bottom",
        fallbackPlacements: ["bottom"],
        html: true
    }));

    const fermer = (sauf = null) => badges.forEach(badge => {
        if (badge !== sauf) bootstrap.Popover.getInstance(badge).hide();
    });

    // Ferme les autres popovers quand on clique ailleurs
    document.addEventListener("click", e => {
        if (!e.target.closest(".popover")) fermer(e.target.closest(".techno-badge, .equipe-contact"));
    });

    document.addEventListener("keydown", e => {
        if (e.key === "Escape") fermer();
    });
});
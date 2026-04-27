const detailsPopup = document.getElementById("details-popup");

document.getElementById("details").addEventListener("click", function (e) {
    e.preventDefault();
    detailsPopup.style.display = "flex";
});

document.querySelectorAll(".close-btn").forEach(btn => {
    btn.addEventListener("click", function () {
        this.closest(".popup").style.display = "none";
    });
});

document.querySelectorAll(".popup").forEach(popup => {
    popup.addEventListener("click", function (e) {
        if (e.target === popup) {
            popup.style.display = "none";
        }
    });
});
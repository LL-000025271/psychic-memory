const track = document.querySelector('.carousel-track');
const cards = document.querySelectorAll('.review-card');
const nextBtn = document.querySelector('.next');
const prevBtn = document.querySelector('.prev');

let index = 0;
const cardWidth = cards[0].offsetWidth + 20; // includes margin

nextBtn.addEventListener('click', () => {
    if (index < cards.length - 3) {
        index++;
        track.style.transform = `translateX(-${index * cardWidth}px)`;
    }
});

prevBtn.addEventListener('click', () => {
    if (index > 0) {
        index--;
        track.style.transform = `translateX(-${index * cardWidth}px)`;
    }
});

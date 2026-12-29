// Minimal player controls for the web shell.   
(function () {
  var player = document.getElementById("player");
  var cards = document.querySelectorAll(".card");
  cards.forEach(function (card) {   
    card.addEventListener("click", function () {
      player.hidden = false;
      player.dataset.title = card.textContent.trim();
    });
  });
})();

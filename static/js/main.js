// EStoquis — main.js

// Smooth scroll para links âncora internos
document.querySelectorAll('a[href^="#"]').forEach(anchor => {
  anchor.addEventListener('click', e => {
    const target = document.querySelector(anchor.getAttribute('href'));
    if (target) {
      e.preventDefault();
      target.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
  });
});

// Destaca o card de endpoint ao copiar o path
document.querySelectorAll('.endpoint-card__header code').forEach(code => {
  code.style.cursor = 'pointer';
  code.title = 'Clique para copiar';
  code.addEventListener('click', () => {
    navigator.clipboard.writeText(code.textContent.trim()).then(() => {
      const original = code.textContent;
      code.textContent = 'Copiado!';
      setTimeout(() => { code.textContent = original; }, 1200);
    });
  });
});

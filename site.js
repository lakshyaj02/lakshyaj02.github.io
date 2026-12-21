const root = document.documentElement;
const theme = document.querySelector('#theme');
const canvas = document.querySelector('canvas');

// Draw the journal masthead.
function draw() {
  if (!canvas) return;
  const ctx = canvas.getContext('2d');
  const style = getComputedStyle(root);
    canvas.width=2200;canvas.height=240;
    ctx.strokeStyle=style.getPropertyValue('--blue');
    ctx.lineWidth=1.6;
    for(let j=0;j<32;j++){
      ctx.beginPath();
      for(let x=0;x<=2200;x+=3)
        ctx.lineTo(x,120+Math.sin(x*.009+j*.09)*Math.sin(x*Math.PI/2200)*102+(j-16)*1.4);
      ctx.stroke();
    }
}
function setTheme(dark) {
  root.classList.toggle('dark',dark);
  theme.setAttribute('aria-pressed',String(dark));
  draw();
}
let dark = false;
try { dark = (localStorage.journalDark || String(dark)) === 'true'; } catch {}
setTheme(dark);
theme.onclick = () => {
  setTheme(!root.classList.contains('dark'));
  try { localStorage.journalDark = root.classList.contains('dark'); } catch {}
};

const filters = document.querySelector('#filters');
if (filters) {
  filters.hidden = false;
  for (const button of filters.children) {
    button.onclick = () => {
      for (const item of filters.children)
        item.setAttribute('aria-pressed',String(item === button));
      for (const row of document.querySelectorAll('.row'))
        row.hidden = button !== filters.firstElementChild && row.dataset.topic !== button.textContent;
    };
  }
}


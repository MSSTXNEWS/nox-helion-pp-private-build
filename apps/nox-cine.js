/* Появление плашек готовым Motion (vendor/motion). Без него или при «меньше движения» всё просто видно. */
window.noxIn=function(els){var M=window.Motion;if(!M||!els.length||matchMedia('(prefers-reduced-motion: reduce)').matches)return;M.animate(els,{opacity:[0,1],y:[24,0]},{duration:.6,delay:M.stagger(.07),ease:[.2,.8,.2,1]})};

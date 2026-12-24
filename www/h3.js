/* H3: окна студий (ref21–24). Добавляет: галерею-ленту внизу (.rf-tape), блок «Инструменты» в правой панели, сворачивание секций. */
(()=>{
const K=window.NOXK,sh=K.q('#sheet');if(!sh)return;
/* CONFIG: имя студии (как в header2 h2 и data-t в #studios) -> {pics:[[файл из kit/pics, подпись, ширина, высота]], tips:[строки]} ; '*' — для всех остальных.
   Файлы и подписи — из kit/pics/MANIFEST.md (studio_XX = порядок studios в citadel/catalog.js). Пути: pics/<файл>.
   tips: только «Esc — закрыть окно» (Esc закрывает #sheet, citadel/catalog.js); остальные клавиши не проверены нажатием. */
const TIPS=['Esc — закрыть окно'];
const CFG={
 '*':{pics:[['e_atelier.jpg','Заготовка 1',960,540],['e_board.jpg','Заготовка 2',960,540],['e_books.jpg','Заготовка 3',960,540],['e_cinema.jpg','Заготовка 4',960,540]],tips:TIPS},
 'Писатель':{pics:[['pics/studio_00.webp','Писатель',400,300],['pics/main_04.webp','Библиотека',400,300],['pics/func_05.webp','Заметки',320,240],['pics/func_13.webp','Экспорт диалога',320,240],['pics/role_35.webp','Память диалога',320,240]],tips:TIPS},
 'Дизайнер':{pics:[['pics/studio_01.webp','Дизайнер',400,300],['pics/studio_04.webp','Бренд',400,300],['pics/studio_05.webp','Холст',400,300],['pics/func_04.webp','Доска',320,240],['pics/role_48.webp','Авто-дизайн',320,240]],tips:TIPS},
 'Юридическая':{pics:[['pics/studio_11.webp','Юридическая',400,300],['pics/main_04.webp','Библиотека',400,300],['pics/role_17.webp','Соответствие источникам',320,240],['pics/role_19.webp','Порядок документов',320,240],['pics/role_20.webp','Сверка источников',320,240]],tips:TIPS},
 'Игры':{pics:[['pics/studio_08.webp','Игры',400,300],['pics/studio_06.webp','Код',400,300],['pics/studio_22.webp','3D',400,300],['pics/role_44.webp','Разведка кода',320,240],['pics/role_45.webp','Кузница',320,240]],tips:TIPS},
 'Мобильные приложения':{pics:[['pics/studio_09.webp','Мобильные приложения',400,300],['pics/studio_10.webp','Сайты',400,300],['pics/role_47.webp','Авто-код',320,240],['pics/role_49.webp','Авто-интерфейс',320,240],['pics/role_50.webp','Авто-веб',320,240]],tips:TIPS},
 'Сайты':{pics:[['pics/studio_10.webp','Сайты',400,300],['pics/studio_09.webp','Мобильные приложения',400,300],['pics/role_48.webp','Авто-дизайн',320,240],['pics/role_49.webp','Авто-интерфейс',320,240],['pics/role_50.webp','Авто-веб',320,240]],tips:TIPS}
};
const run=()=>{if(sh.hidden||!sh.classList.contains('rf-studio'))return;const box=sh.querySelector('.box'),side=box&&box.querySelector(':scope>.rf-side'),tape=box&&box.querySelector(':scope>.rf-tape'),h=box&&box.querySelector('header2 h2');
 if(!side||!tape||!h||!K.once(side,'h3'))return;const name=h.textContent.trim(),c=CFG[name]||CFG['*'];
 const gal=K.el('div','h3-gal',c.pics.map(([p,n,w,hh])=>`<a class="h3-it" href="${p}" data-pswp-width="${w}" data-pswp-height="${hh}"><i style="background-image:url(${p})"></i><span>${n}</span></a>`).join(''));
 tape.prepend(K.el('small','',"Заготовки"),gal);
 /* просмотр картинок: PhotoSwipe уже в vendor */
 gal.addEventListener('click',e=>{const a=e.target.closest('a');if(!a)return;e.preventDefault();e.stopPropagation();window.NOXgallery&&window.NOXgallery(c.pics.map(([src,,w,hh])=>({src,width:w,height:hh})),[...gal.children].indexOf(a))});
 side.appendChild(K.el('section','h3-tips',`<h3>Клавиши</h3><ul>${c.tips.map(t=>`<li>${t}</li>`).join('')}</ul>`));
 K.qa('section>h3',side).forEach(t=>{t.tabIndex=0;t.setAttribute('role','button');t.onclick=e=>{e.stopPropagation();t.parentElement.classList.toggle('h3-min')};t.onkeydown=e=>{if(e.key==='Enter')t.onclick(e)}});
};
let tm=0;new MutationObserver(()=>{if(!tm)tm=setTimeout(()=>{tm=0;run()},250)}).observe(sh,{attributes:true,childList:true,subtree:true});
})();

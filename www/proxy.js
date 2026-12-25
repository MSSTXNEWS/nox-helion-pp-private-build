// Под Jupyter-прокси (/proxy/8091/...) запросы /api/ идут с тем же префиксом.
(function(){var m=location.pathname.match(/^.*?\/proxy\/(absolute\/)?\d+/);if(!m)return;var f=window.fetch;
window.fetch=function(u,o){if(typeof u==='string'&&u.indexOf('/api/')===0)u=m[0]+u;return f.call(this,u,o)}})();

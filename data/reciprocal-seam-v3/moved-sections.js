(() => {
  function followBookmark() {
    const link = document.getElementById(location.hash.slice(1));
    if (!link?.matches('.rs3-moved-sections a')) return;
    const destination = new URL(link.href);
    destination.search = location.search;
    location.replace(destination.href);
  }
  followBookmark();
  addEventListener('hashchange', followBookmark);
})();

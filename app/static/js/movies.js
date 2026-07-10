const searchInput = document.getElementById("movie-search-input");
const limitSelect = document.getElementById("movie-limit-select");
const sortSelect = document.getElementById("movie-sort-select");
const movieGrid = document.getElementById("movie-grid");
const resultCount = document.getElementById("movie-result-count");

let searchTimeout = null;

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function renderGenres(genres) {
  if (!Array.isArray(genres)) {
    return "";
  }

  return genres.map(escapeHtml).join(", ");
}

function renderPoster(movie) {
  if (movie.poster_url) {
    return `
      <div class="movie-poster has-real-poster">
        <img class="movie-poster-image" src="${escapeHtml(movie.poster_url)}" alt="${escapeHtml(movie.title)} poster">
      </div>
    `;
  }

  return `
    <div class="movie-poster">
      <div class="movie-poster-content">
        <div class="movie-poster-id">#${escapeHtml(movie._id)}</div>
        <div class="movie-poster-title">${escapeHtml(movie.title)}</div>
        ${movie.release_year ? `<div class="movie-poster-year">${escapeHtml(movie.release_year)}</div>` : ""}
      </div>
    </div>
  `;
}

function renderRating(movie) {
  if (!movie.review_count || !movie.average_rating) {
    return "";
  }

  return `
    <div class="movie-meta-small">
      ★ ${Number(movie.average_rating).toFixed(2)} · ${escapeHtml(movie.review_count)} reviews
    </div>
  `;
}

function renderMovie(movie, userId) {
  const detailUrl = `/movies/${encodeURIComponent(movie._id)}?user_id=${encodeURIComponent(userId)}`;

  const secondaryMeta = movie.director
    ? `Directed by ${escapeHtml(movie.director)}`
    : movie.release_year
      ? escapeHtml(movie.release_year)
      : "";

  return `
    <a class="movie-card" href="${detailUrl}">
      ${renderPoster(movie)}

      <div class="movie-card-body">
        <h2>${escapeHtml(movie.title)}</h2>
        <div class="movie-genres">${renderGenres(movie.genres)}</div>
        ${renderRating(movie)}
        ${secondaryMeta ? `<div class="movie-meta-small">${secondaryMeta}</div>` : ""}
      </div>
    </a>
  `;
}

async function fetchMovies() {
  if (!searchInput || !limitSelect || !sortSelect || !movieGrid || !resultCount) {
    return;
  }

  const userId = movieGrid.dataset.userId || "1";
  const search = searchInput.value.trim();
  const limit = limitSelect.value || "100";
  const sortBy = sortSelect.value || "score";

  const params = new URLSearchParams({
    search,
    limit,
    sort_by: sortBy,
    page: "1",
  });

  const response = await fetch(`/api/movies?${params.toString()}`);
  const payload = await response.json();

  if (payload.status !== "ok") {
    return;
  }

  movieGrid.dataset.sortBy = sortBy;

  movieGrid.innerHTML = payload.movies
    .map((movie) => renderMovie(movie, userId))
    .join("");

  resultCount.textContent = `${payload.total} movies found`;
}

function scheduleSearch() {
  clearTimeout(searchTimeout);
  searchTimeout = setTimeout(fetchMovies, 250);
}

if (searchInput) {
  searchInput.addEventListener("input", scheduleSearch);
}

if (limitSelect) {
  limitSelect.addEventListener("change", fetchMovies);
}

if (sortSelect) {
  sortSelect.addEventListener("change", fetchMovies);
}
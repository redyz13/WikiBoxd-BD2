const searchInput = document.getElementById("movie-search");
const limitInput = document.getElementById("movie-limit");
const movieGrid = document.getElementById("movie-grid");
const resultsInfo = document.getElementById("results-info");
const previousButton = document.getElementById("previous-page");
const nextButton = document.getElementById("next-page");

let currentPage = 1;
let debounceTimer = null;

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function renderMovies(movies) {
  movieGrid.innerHTML = "";

  if (movies.length === 0) {
    movieGrid.innerHTML = `
      <div class="wb-card p-4">
        <p class="mb-0 text-muted">No movies found.</p>
      </div>
    `;
    return;
  }

  movies.forEach((movie) => {
    const genres = Array.isArray(movie.genres) ? movie.genres.join(", ") : "";
    const tile = document.createElement("a");

    tile.className = "movie-tile";
    tile.href = `/movies/${movie._id}`;
    tile.innerHTML = `
      <div class="movie-poster">
        <div class="movie-poster-content">
          <div class="movie-poster-id">#${escapeHtml(movie._id)}</div>
          <div class="movie-poster-title">${escapeHtml(movie.title)}</div>
          <div class="movie-genres mt-2">${escapeHtml(genres)}</div>
        </div>
      </div>
    `;

    movieGrid.appendChild(tile);
  });
}

function updatePagination(page, limit, total) {
  previousButton.disabled = page <= 1;
  nextButton.disabled = page * limit >= total;
}

async function loadMovies({ resetPage = false } = {}) {
  if (resetPage) {
    currentPage = 1;
  }

  const search = searchInput.value.trim();
  const limit = Math.max(1, Math.min(Number(limitInput.value) || 20, 100));

  const params = new URLSearchParams({
    page: currentPage,
    limit,
  });

  if (search !== "") {
    params.set("search", search);
  }

  movieGrid.classList.add("is-loading");

  try {
    const response = await fetch(`/api/movies?${params.toString()}`);
    const data = await response.json();

    if (data.status !== "ok") {
      throw new Error(data.error || "Movie search failed.");
    }

    renderMovies(data.movies);

    resultsInfo.textContent = `Showing page ${data.page} with ${data.movies.length} movies. Total results: ${data.total}.`;

    updatePagination(data.page, data.limit, data.total);
  } catch (error) {
    movieGrid.innerHTML = `
      <div class="wb-card p-4">
        <p class="mb-0 text-danger">${escapeHtml(error.message)}</p>
      </div>
    `;
  } finally {
    movieGrid.classList.remove("is-loading");
  }
}

function debouncedLoadMovies() {
  clearTimeout(debounceTimer);

  debounceTimer = setTimeout(() => {
    loadMovies({ resetPage: true });
  }, 250);
}

searchInput.addEventListener("input", debouncedLoadMovies);
limitInput.addEventListener("input", debouncedLoadMovies);

previousButton.addEventListener("click", () => {
  if (currentPage > 1) {
    currentPage -= 1;
    loadMovies();
  }
});

nextButton.addEventListener("click", () => {
  currentPage += 1;
  loadMovies();
});
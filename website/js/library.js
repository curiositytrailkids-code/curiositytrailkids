// Loads ebooks/library.json and renders cards.
(function () {
  function thumbFor(title) {
    var d = document.createElement("div");
    d.className = "thumb";
    d.textContent = title;
    return d;
  }

  function card(book) {
    var el = document.createElement("article");
    el.className = "card";

    var thumb;
    if (book.cover) {
      thumb = document.createElement("img");
      thumb.className = "cover";
      thumb.src = book.cover;
      thumb.alt = "Cover of " + book.title;
      thumb.width = 300;
      thumb.height = 400;
      thumb.loading = "lazy";
      thumb.onerror = function () {
        this.replaceWith(thumbFor(book.title));
      };
    } else {
      thumb = thumbFor(book.title);
    }

    var body = document.createElement("div");
    body.className = "body";

    var h3 = document.createElement("h3");
    h3.textContent = book.title;

    var meta = document.createElement("div");
    meta.className = "meta";
    var age = book.age_label || ("Ages " + (book.age_range || ""));
    meta.textContent =
      (book.pages ? book.pages + " pages · " : "") +
      age +
      (book.topic ? " · " + book.topic : "");

    var p = document.createElement("p");
    p.textContent = book.summary || "";
    p.style.margin = "0";

    var a = document.createElement("a");
    a.className = "button";
    a.href = book.pdf;
    a.setAttribute("download", "");
    a.textContent = "Free PDF download";

    body.append(h3, meta, p, a);
    if (book.slug) {
  var more = document.createElement("a");
  more.href = "books/" + book.slug + ".html";
  more.textContent = "About " + book.title;
  body.append(more);
}
    el.append(thumb, body);
    return el;
  }

  function render(container, books) {
    container.textContent = "";
    if (!books.length) {
      var empty = document.createElement("p");
      empty.className = "empty";
      empty.textContent = "No ebooks match yet. Check back soon!";
      container.appendChild(empty);
      return;
    }
    books.forEach(function (b) {
      container.appendChild(card(b));
    });
  }

  fetch("ebooks/library.json")
    .then(function (r) {
      return r.json();
    })
    .then(function (lib) {
      var books = (lib.ebooks || []).filter(function (b) {
        return (b.status || "published") === "published";
      });

      var featured = document.getElementById("featured");
      if (featured) render(featured, books.slice(0, 3));

      var list = document.getElementById("library-list");
      if (list) {
        render(list, books);
        document.querySelectorAll(".filters button").forEach(function (btn) {
          btn.addEventListener("click", function () {
            document.querySelectorAll(".filters button").forEach(function (b) {
              b.setAttribute("aria-pressed", "false");
            });
            btn.setAttribute("aria-pressed", "true");
            var cat = btn.dataset.cat;
            render(
              list,
              cat
                ? books.filter(function (b) {
                    return b.category === cat;
                  })
                : books
            );
          });
        });
      }
    })
    .catch(function () {
      document.querySelectorAll("#featured, #library-list").forEach(function (c) {
        if (c) c.textContent = "The library could not be loaded right now.";
      });
    });
})();

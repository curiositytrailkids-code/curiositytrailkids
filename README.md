# Curiosity Trail Kids

Free, static ebook library on GitHub Pages. AI drafts content, a person approves it.

```
Run "Generate ebook draft" -> Gemini writes content.json -> ReportLab builds the PDF
-> draft pull request -> you review and merge -> Pages deploys
```

Nothing is published until a pull request is merged into `main`.

## One-time setup

A parent or guardian should own the GitHub and Google accounts.

1. Create a GitHub repository and push these files to `main`. On a free GitHub plan, Pages needs a **public** repository.
   - Name it `curiositytrailkids.github.io` (inside an account called `curiositytrailkids`) to get `https://curiositytrailkids.github.io/`.
   - Any other name works too; the URL becomes `https://<account>.github.io/<repo>/`. The site uses relative links, so both work.
2. **Settings > Pages**: set Source to **GitHub Actions**.
3. **Settings > Secrets and variables > Actions**: add a secret named `GEMINI_API_KEY` (create a separate key in Google AI Studio for this project).
4. **Settings > Actions > General > Workflow permissions**: choose *Read and write permissions* and tick **Allow GitHub Actions to create and approve pull requests**.
5. **Settings > Branches**: add a protection rule for `main` that requires a pull request before merging (optional but recommended).
6. Push to `main`. The deploy workflow publishes the site, including the sample ebook.

## Make a new ebook

1. **Actions > Generate ebook draft > Run workflow**. Enter title, category (Reading, Counting, Adventures, Explore or Experiments), topic, phonics sound, age range, page count (10 to 17) and model.
2. Open the draft pull request it creates. Download the PDF from *Files changed* and read it all.
3. Work through the checklist in the PR. To fix text, edit `ebooks/<slug>/content.json` on the PR branch, then rebuild locally:
   ```
   pip install -r requirements.txt
   python scripts/build_pdf.py --slug <slug>
   python scripts/update_library.py
   ```
4. Mark the PR ready and merge. The site updates within a minute or two.

## Try it locally

```
pip install reportlab
python scripts/build_pdf.py --slug pip-and-the-map
python scripts/update_library.py
```

To preview the site, run the "Assemble site" commands from `deploy-pages.yml` in a terminal, then `python -m http.server --directory _site 8000`.

## Notes

- `pip-and-the-map` is a short **sample** (11 pages, short a phonics) written by hand to test the pipeline. Review it, or delete `ebooks/pip-and-the-map` and generate your own.
- Gemini model names and free-tier limits change. Check Google AI Studio and update the `model` input default in `generate-ebook.yml` and `scripts/generate_content.py` if needed.
- Google's free tier may use submitted content to improve its products. Never put private or children's information in prompts.
- Add your logo at `assets/logo/logo.png` and the PDFs will use it instead of the text mark.
- Pages is for static sites. Keep this to a free educational library, not a store.
- Edit the contact line on `website/support.html` before launch.

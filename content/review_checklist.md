## Review checklist (nothing is published until this PR is merged)

Open the PDF in this PR (Files changed) and tick each box before merging.

**Content**
- [ ] Facts are accurate (check anything you are not sure of against a trusted source)
- [ ] Language suits the stated age range
- [ ] Learning objectives match what the pages actually teach
- [ ] Puzzle answers in the parent guide are correct

**Safety**
- [ ] Every activity is safe; adult supervision is mentioned where needed
- [ ] No scary, violent, commercial or personal content

**Formatting**
- [ ] No text running off pages or awkward page breaks
- [ ] Cover, certificate and page numbers look right

**Copyright**
- [ ] Stories and characters are original, not copied from existing books or brands
- [ ] Any images used are your own or properly licensed

If something is wrong, edit `content.json` on this branch, run `python scripts/build_pdf.py --slug <slug>` and `python scripts/update_library.py`, then push.

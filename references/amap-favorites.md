# Amap Favorites Browser Notes

Use the host browser to open the guide, scroll its list and export the rendered HTML. If export is unavailable, collect visible place names and addresses and check the total before matching. Wait for all entries to load. If the displayed total does not match, report the incomplete extraction.

## Amap search and matching

Search with the target city included, for example:

```text
https://www.amap.com/ssr/search?query=<URL-encoded city + " " + place name>
```

Prefer the visible result card and detail panel from a fresh snapshot. A result
is only a match when the name and city/address agree. Record ambiguous and
missing entries instead of forcing the top result.

Observed selectors from the 2026-12 workflow (verify against a fresh snapshot
before using):

- Search result card: `article[aria-label]`
- POI favorite button: `button.ActionBar_iconButton__i4PGf`, filtered by `收藏`
- Existing favorite row: `div.FavoriteItemMenu_moreIconWrapper__baZ5I`
- Folder item card: `div.FolderItemCard_card__V5DQE`
- Folder item name: `div.FolderItemCard_name__cJvNQ`

If a click times out on the favorite button, focus it and press Enter. Re-sync
after navigation or after any action whose effect is not visible.

## Folder write

1. Add the POI to favorites. It initially goes to `默认收藏夹`.
2. Open the favorites list and hover/scroll the new row into view.
3. Open the row menu, choose `添加到`, select the target folder radio, and click
   `添 加`.
4. Open the target folder page and read the visible count and names.
5. Verify that the count increased by exactly the number of new unique places.

Do not use the UI to delete or move unrelated favorites. If the target folder
already contains the same POI, record it as a duplicate instead of creating a
second copy.

## Final checks

- Expected folder count = count before + accepted unique additions.
- Compare the folder names with the source JSON using `compare_places.py`.
- Report ambiguous, missing, duplicate, and excluded entries explicitly.
- Confirm the visible Amap account before the first write, and never expose
  cookies, passwords, tokens, or complete authorization URLs in the report.

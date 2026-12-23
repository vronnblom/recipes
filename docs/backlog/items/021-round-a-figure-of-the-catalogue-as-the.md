# 021. Round a figure of the catalogue as the catalogue writes it

- **Status:** Open
- **Closed:** none
- **Opened:** 2026-12-22

The page of the ingredients' figures can show a figure one last digit lower than the catalogue's own number rounds to. `figure()` in `tools/build_site.py` rounds a float as the number the float holds ([How a figure is written](../../components/nutrients.md#how-a-figure-is-written)). `Site.figure_rows` gives it each figure of an ingredient as a float, as the catalogue's file was read. The same rows go into the application's data, as `per_100g` (AD-16 in the [application data](../../reference/application-data.md#the-ingredients-figures)), so the fault is there too. A figure written `0.15` in `catalogue/ingredients.toml` is a float that holds a little less than 0.15. So the page would show `0.1`, where an exact tie goes up and 0.15 is `0.2`.

A recipe's estimate does not have the fault: `Site.sum` reads each number as it is written, with `exact()`, and adds up fractions.

No figure of the catalogue is shown wrongly today. A script outside the repository wrote all 47 ingredients' figures both ways on 2026-12-22, and no two differ. A figure with two decimals that ends in 5 would: Livsmedelsdatabasen and FoodData Central give two decimals. It was found while the script's `figure()` was written to match the build's.

**What would close it:** the page of the ingredients' figures, and the application's data with it, writes a figure from the number as the catalogue writes it, as the estimate does. A test in `tests/test_build_site.py` gives an ingredient of the small collection a figure of `0.15`, and finds `0.2` in its entry. The cases of `tests/figures.json` stay as they are: they say how a float is written, for the build and for the script.

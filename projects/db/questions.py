import marimo

__generated_with = "0.24.2"
app = marimo.App(width="medium")


@app.cell
def _():
    import marimo as mo

    return (mo,)


@app.cell
def _(mo):
    mo.md("""
    # ArenaForge Sports - Part B

    ## Ten business questions

    I will add the answers after this commit.

    ## 1. How I Know These Numbers Are Right

    ## 2. Working With the Agent

    ## 3. Reading It Back

    I expect 480 rows when I join matches, tournaments, and the home and away registrations, before GROUP BY.

    There are 480 matches, and each match belongs to one tournament and has two registrations. So I expect the number of rows to stay the same.

    ## 4. Going Further

    ## 5. Time Spent
    """)
    return


if __name__ == "__main__":
    app.run()

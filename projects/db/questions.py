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

    I use SQL to answer 10 questions about our fictional sports tournaments.
    The data covers November 2025 to October 2026, and all money is in USD.
    """)
    return


@app.cell
def _(mo):
    from datetime import date, timedelta
    import duckdb
    import matplotlib.pyplot as plt

    as_of = "2026-10-31"
    start_90 = (date.fromisoformat(as_of) - timedelta(days=89)).isoformat()
    database = mo.notebook_dir() / "database.duckdb"
    data_dir = mo.notebook_dir() / "data"

    def ask(sql):
        with duckdb.connect(str(database), read_only=True) as _con:
            return _con.sql(sql).pl()

    return as_of, ask, data_dir, plt, start_90


@app.cell
def _(as_of, ask, mo):
    q1 = ask(f"""
        SELECT tournament_name, sport, total_revenue, total_cost, net_profit
        FROM vw_tournament_finances
        WHERE end_date <= '{as_of}'
        ORDER BY net_profit DESC
    """)
    mo.vstack([
        mo.md("## 1. Which tournaments made the most profit?"),
        mo.ui.table(q1),
        mo.md(f"Answer: {q1['tournament_name'][0]} made the most profit: ${float(q1['net_profit'][0]):,.2f}.")
    ])
    return (q1,)


@app.cell
def _(as_of, ask, mo):
    q2 = ask(f"""
        SELECT sport, COUNT(*) AS tournaments,
               SUM(total_revenue) AS revenue,
               SUM(total_cost) AS costs,
               SUM(net_profit) AS profit
        FROM vw_tournament_finances
        WHERE end_date <= '{as_of}'
        GROUP BY sport
        ORDER BY revenue DESC
    """)
    _most_profit = q2.sort("profit", descending=True)
    mo.vstack([
        mo.md("## 2. Which sport made the most revenue and profit?"),
        mo.ui.table(q2),
        mo.md(f"Answer: {q2['sport'][0]} had the most revenue (${float(q2['revenue'][0]):,.2f}). "
              f"{_most_profit['sport'][0]} had the most profit (${float(_most_profit['profit'][0]):,.2f}).")
    ])
    return (q2,)


@app.cell
def _(as_of, ask, mo):

    q3 = ask(f"""
        SELECT e.entrant_name, e.sport,
               COUNT(m.match_id) AS matches_played,
               CASE WHEN COUNT(m.match_id) = 0 THEN 0
                    ELSE ROUND(100.0 * SUM(CASE
                        WHEN m.home_registration_id = r.registration_id
                             AND m.home_score > m.away_score THEN 1
                        WHEN m.away_registration_id = r.registration_id
                             AND m.away_score > m.home_score THEN 1
                        ELSE 0 END) / COUNT(m.match_id), 1)
               END AS win_rate_pct
        FROM entrants e
        LEFT JOIN registrations r ON e.entrant_id = r.entrant_id
        LEFT JOIN matches m ON (m.home_registration_id = r.registration_id
                                OR m.away_registration_id = r.registration_id)
                           AND m.starts_at <= '{as_of} 23:59:59'
        GROUP BY e.entrant_id, e.entrant_name, e.sport
        ORDER BY win_rate_pct DESC, matches_played DESC, e.entrant_name
    """)
    mo.vstack([
        mo.md("## 3. Which entrants won the highest percentage of matches?"),
        mo.ui.table(q3),
        mo.md(f"Answer: {q3['entrant_name'][0]} had the highest win rate: "
              f"{float(q3['win_rate_pct'][0]):.1f}% in {q3['matches_played'][0]} matches. "
              "Entrants without matches are also included with 0%.")
    ])
    return


@app.cell
def _(as_of, ask, mo):
    q4 = ask(f"""
        SELECT t.sport,
               COUNT(DISTINCT r.registration_id) AS registrations,
               COALESCE(SUM(p.amount), 0) AS registration_revenue
        FROM tournaments t
        LEFT JOIN registrations r ON t.tournament_id = r.tournament_id
        LEFT JOIN registration_payments p ON r.registration_id = p.registration_id
        WHERE t.start_date <= '{as_of}'
        GROUP BY t.sport
        ORDER BY registrations DESC, t.sport
    """)
    _most_revenue = q4.sort("registration_revenue", descending=True)
    mo.vstack([
        mo.md("## 4. Which sport had the most registrations and entry-fee revenue?"),
        mo.ui.table(q4),
        mo.md(f"Answer: {q4['sport'][0]} had the most registrations ({q4['registrations'][0]}). "
              f"{_most_revenue['sport'][0]} collected the most in entry fees "
              f"(${float(_most_revenue['registration_revenue'][0]):,.2f}).")
    ])
    return


@app.cell
def _(ask, mo):
    q5 = ask("""
        SELECT e.entrant_name, e.sport
        FROM entrants e
        LEFT JOIN registrations r ON e.entrant_id = r.entrant_id
        WHERE r.registration_id IS NULL
        ORDER BY e.sport, e.entrant_name
    """)
    mo.vstack([
        mo.md("## 5. Which entrants never registered?"),
        mo.ui.table(q5),
        mo.md(f"Answer: {q5.height} entrants have never registered for a tournament.")
    ])
    return


@app.cell
def _(ask, mo):
    q6 = ask("""
        SELECT s.sponsor_name, COUNT(sp.sponsorship_id) AS sponsorships,
               COALESCE(SUM(sp.amount_received), 0) AS total_contributed
        FROM sponsors s
        LEFT JOIN sponsorships sp ON s.sponsor_id = sp.sponsor_id
        GROUP BY s.sponsor_id, s.sponsor_name
        ORDER BY total_contributed DESC, s.sponsor_name
    """)
    mo.vstack([
        mo.md("## 6. Which sponsors contributed the most money?"),
        mo.ui.table(q6),
        mo.md(f"Answer: {q6['sponsor_name'][0]} contributed the most "
              f"(${float(q6['total_contributed'][0]):,.2f}). "
              "The table also includes sponsors with no agreements.")
    ])
    return


@app.cell
def _(ask, mo):
    q7 = ask("""
        SELECT r.registration_id, t.tournament_name, e.entrant_name,
               r.fee_due, COALESCE(SUM(p.amount), 0) AS total_paid,
               ROUND(COALESCE(SUM(p.amount), 0) - r.fee_due, 2) AS difference
        FROM registrations r
        JOIN tournaments t ON r.tournament_id = t.tournament_id
        JOIN entrants e ON r.entrant_id = e.entrant_id
        LEFT JOIN registration_payments p ON r.registration_id = p.registration_id
        GROUP BY r.registration_id, t.tournament_name, e.entrant_name, r.fee_due
        HAVING ROUND(COALESCE(SUM(p.amount), 0) - r.fee_due, 2) <> 0
        ORDER BY r.registration_id
    """)
    mo.vstack([
        mo.md("## 7. Which registrations have incorrect payments?"),
        mo.ui.table(q7),
        mo.md(f"Answer: {q7.height} registrations have incorrect totals: "
              f"{q7['registration_id'].to_list()}. "
              "Registration 11 paid $17 too little and 107 paid $20 too much.")
    ])
    return (q7,)


@app.cell
def _(as_of, ask, mo):
    q8 = ask(f"""
        SELECT t.tournament_name,
               COUNT(m.match_id) AS matches_played,
               COUNT(DISTINCT CASE WHEN m.home_score > m.away_score
                    THEN h.entrant_id ELSE a.entrant_id END) AS different_winners,
               ROUND(AVG(m.spectators), 0) AS avg_spectators
        FROM matches m
        JOIN tournaments t ON m.tournament_id = t.tournament_id
        JOIN registrations h ON m.home_registration_id = h.registration_id
        JOIN registrations a ON m.away_registration_id = a.registration_id
        WHERE t.end_date <= '{as_of}'
        GROUP BY t.tournament_id, t.tournament_name
        ORDER BY t.tournament_id
    """)
    mo.vstack([
        mo.md("## 8. How many matches, winners and spectators did each tournament have?"),
        mo.ui.table(q8),
        mo.md(f"Answer: {q8.height} tournaments had {sum(q8['matches_played'])} matches in total. "
              f"The first tournament had {q8['different_winners'][0]} different winners "
              f"and {float(q8['avg_spectators'][0]):.0f} spectators per match on average.")
    ])
    return (q8,)


@app.cell
def _(as_of, ask, mo, start_90):
    q9 = ask(f"""
        SELECT category, COUNT(*) AS expenses, SUM(amount) AS total_spent
        FROM event_expenses
        WHERE spent_on BETWEEN '{start_90}' AND '{as_of}'
        GROUP BY category
        ORDER BY total_spent DESC
    """)
    mo.vstack([
        mo.md("## 9. My question: Which costs were highest in the last 90 days?"),
        mo.ui.table(q9),
        mo.md(f"Answer: From {start_90} to {as_of}, {q9['category'][0]} was the "
              f"largest cost (${float(q9['total_spent'][0]):,.2f}).")
    ])
    return


@app.cell
def _(ask, mo):
    q10 = ask("""
        SELECT e.entrant_name, e.sport,
               COUNT(p.payout_id) AS prizes,
               COALESCE(SUM(p.amount), 0) AS prize_money
        FROM entrants e
        LEFT JOIN registrations r ON e.entrant_id = r.entrant_id
        LEFT JOIN prize_payouts p ON r.registration_id = p.registration_id
        GROUP BY e.entrant_id, e.entrant_name, e.sport
        ORDER BY prize_money DESC, e.entrant_name
    """)
    mo.vstack([
        mo.md("## 10. My question: Which entrants earned the most prize money?"),
        mo.ui.table(q10),
        mo.md(f"Answer: {q10['entrant_name'][0]} earned the most prize money: "
              f"${float(q10['prize_money'][0]):,.2f} from {q10['prizes'][0]} prizes.")
    ])
    return


@app.cell
def _(mo):
    mo.md("""
    ## 1. How I Know These Numbers Are Right

    I checked two answers another way. First, I compared the finance view
    with the money in the original tables. Second, I checked the incorrect
    payments using the CSV files instead of SQL.
    """)
    return


@app.cell
def _(ask, mo, q1):
    # Check question 1: add the money directly from the two source tables.
    _raw = ask("""
        SELECT (SELECT SUM(amount) FROM registration_payments)
             + (SELECT SUM(amount_received) FROM sponsorships) AS revenue
    """)
    _raw_total = float(_raw["revenue"][0])
    _view_total = float(sum(q1["total_revenue"]))
    assert abs(_raw_total - _view_total) < 0.01
    mo.md(f"Revenue check: raw tables = ${_raw_total:,.2f}; "
          f"finance view = ${_view_total:,.2f}. Both agree.")
    return


@app.cell
def _(data_dir, mo, q7):
    import csv

    # Check question 7: calculate payments by reading CSVs without SQL.
    _paid = {}
    with open(data_dir / "registration_payments.csv", newline="", encoding="utf-8") as _file:
        for _row in csv.DictReader(_file):
            _id = int(_row["registration_id"])
            _paid[_id] = round(_paid.get(_id, 0) + float(_row["amount"]), 2)

    _wrong = []
    with open(data_dir / "registrations.csv", newline="", encoding="utf-8") as _file:
        for _row in csv.DictReader(_file):
            _id = int(_row["registration_id"])
            if _paid.get(_id, 0) != float(_row["fee_due"]):
                _wrong.append(_id)

    _sql_wrong = q7["registration_id"].to_list()
    assert _wrong == _sql_wrong == [11, 107]
    mo.md(f"Payment check: CSV = {_wrong}; SQL = {_sql_wrong}. Both agree.")
    return


@app.cell
def _(mo):
    mo.md("""
    ## 2. Working With the Agent

    I checked the AI-generated finance query because joining payments and
    expenses directly could count the same money more than once. The database
    uses separate views to calculate these totals. I checked the result against
    the original payment and sponsorship tables. The check is in Section 1 above,
    and the views are in Part A, Section 7.

    ## 3. Reading It Back

    Before writing the answers, I predicted 480 rows for the joins in Question 8.
    There are 480 matches. Each match belongs to one tournament, with one home
    registration and one away registration. So the joins should keep 480 rows.
    One row in the final result of Question 8 represents one tournament,
    with its number of matches, different winners and average spectators.
    """)
    return


@app.cell
def _(ask, mo, q8):
    _joined = ask("""
        SELECT COUNT(*) AS n
        FROM matches m
        JOIN tournaments t ON m.tournament_id = t.tournament_id
        JOIN registrations h ON m.home_registration_id = h.registration_id
        JOIN registrations a ON m.away_registration_id = a.registration_id
    """)["n"][0]
    _total_matches = sum(q8["matches_played"])
    assert _joined == _total_matches == 480
    mo.md(f"Prediction: 480 rows. Result before GROUP BY: {_joined} rows. "
          f"Question 8 has {q8.height} tournament rows after GROUP BY. "
          "My prediction was correct.")
    return


@app.cell
def _(mo):
    mo.md("""
    ## 4. Going Further

    I made a bar chart using the profits from Question 2. This makes it easier
    to compare the four sports than reading only a table.
    """)
    return


@app.cell
def _(plt, q2):
    _fig, _ax = plt.subplots(figsize=(7, 4))
    _ax.bar(q2["sport"].to_list(), [float(_x) for _x in q2["profit"].to_list()])
    _ax.set_title("Profit by sport")
    _ax.set_xlabel("Sport")
    _ax.set_ylabel("Profit (USD)")
    _fig.tight_layout()
    _fig
    return


@app.cell
def _(mo):
    mo.md("""
    ## 5. Time Spent

    Approximately 8 hours were spent on this assignment, broken down as follows:

    - Reading and understanding the requirements: 1 hours
    - Designing and planning the solution: 2 hours
    - Implementation and coding with AI: 1.5 hours
    - Testing, debugging and adding: 1.5 hours
    - Writing final markdows: 2 hours
    """)
    return


if __name__ == "__main__":
    app.run()

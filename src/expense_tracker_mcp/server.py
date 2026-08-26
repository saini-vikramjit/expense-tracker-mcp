from datetime import date as _date
from typing import Optional

from fastmcp import FastMCP

from expense_tracker_mcp.db import get_connection

mcp = FastMCP("expense-tracker-mcp")

CATEGORIES = {
    "Food": ["Groceries", "Restaurant", "Coffee", "Vegetables", "Snacks"],
    "Health": ["Pharmacy", "Doctor", "Fitness", "Insurance"],
    "Entertainment": ["Streaming", "Movies", "Games", "Events"],
    "Transport": ["Metro", "Auto", "Taxi", "Fuel", "Bus"],
    "Shopping": ["Clothing", "Electronics", "Home", "Gifts"],
    "Utilities": ["Electricity", "Internet", "Water", "Gas", "Phone"],
}


@mcp.resource("expense://categories")
def get_categories() -> dict:
    """The list of expense categories and their sub-categories."""
    return CATEGORIES



@mcp.tool
def add_expense(
    amount: float,
    category: str,
    date: Optional[str] = None,
    sub_category: Optional[str] = None,
    note: Optional[str] = None,
) -> dict:
    """Add a new expense record.

    Args:
        amount: The amount spent.
        category: The expense category (e.g. "Food", "Transport").
        date: The expense date as YYYY-MM-DD. Defaults to today if omitted.
        sub_category: An optional sub-category (e.g. "Groceries").
        note: An optional free-text note.

    Returns:
        The newly created expense record, including its assigned id.
    """
    expense_date = date or _date.today().isoformat()

    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO expenses (date, amount, category, sub_category, note)
            VALUES (?, ?, ?, ?, ?)
            """,
            (expense_date, amount, category, sub_category, note),
        )
        new_id = cursor.lastrowid
        row = conn.execute(
            "SELECT * FROM expenses WHERE id = ?", (new_id,)
        ).fetchone()

    return dict(row)


@mcp.tool
def list_expenses(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    category: Optional[str] = None,
    sub_category: Optional[str] = None,
    limit: Optional[int] = None,
) -> list[dict]:
    """List expense records, optionally filtered.

    Args:
        start_date: Only include expenses on or after this date (YYYY-MM-DD).
        end_date: Only include expenses on or before this date (YYYY-MM-DD).
        category: Only include expenses matching this category exactly.
        sub_category: Only include expenses matching this sub-category exactly.
        limit: Maximum number of records to return, most recent first.

    Returns:
        A list of matching expense records.
    """
    query = "SELECT * FROM expenses WHERE 1=1"
    params: list = []

    if start_date:
        query += " AND date >= ?"
        params.append(start_date)
    if end_date:
        query += " AND date <= ?"
        params.append(end_date)
    if category:
        query += " AND category = ?"
        params.append(category)
    if sub_category:
        query += " AND sub_category = ?"
        params.append(sub_category)

    query += " ORDER BY date DESC, id DESC"

    if limit:
        query += " LIMIT ?"
        params.append(limit)

    with get_connection() as conn:
        rows = conn.execute(query, params).fetchall()

    return [dict(row) for row in rows]


@mcp.tool
def edit_expense(
    expense_id: int,
    date: Optional[str] = None,
    amount: Optional[float] = None,
    category: Optional[str] = None,
    sub_category: Optional[str] = None,
    note: Optional[str] = None,
) -> dict:
    """Edit an existing expense record. Only provided fields are updated.

    Args:
        expense_id: The id of the expense to edit.
        date: New date as YYYY-MM-DD, if changing.
        amount: New amount, if changing.
        category: New category, if changing.
        sub_category: New sub-category, if changing.
        note: New note, if changing.

    Returns:
        The updated expense record.

    Raises:
        ValueError: If no expense exists with the given id, or no fields
            were provided to update.
    """
    updates = {}
    if date is not None:
        updates["date"] = date
    if amount is not None:
        updates["amount"] = amount
    if category is not None:
        updates["category"] = category
    if sub_category is not None:
        updates["sub_category"] = sub_category
    if note is not None:
        updates["note"] = note

    if not updates:
        raise ValueError("No fields provided to update.")

    with get_connection() as conn:
        existing = conn.execute(
            "SELECT * FROM expenses WHERE id = ?", (expense_id,)
        ).fetchone()
        if existing is None:
            raise ValueError(f"No expense found with id {expense_id}.")

        set_clause = ", ".join(f"{field} = ?" for field in updates)
        params = list(updates.values()) + [expense_id]
        conn.execute(f"UPDATE expenses SET {set_clause} WHERE id = ?", params)

        row = conn.execute(
            "SELECT * FROM expenses WHERE id = ?", (expense_id,)
        ).fetchone()

    return dict(row)


@mcp.tool
def delete_expense(expense_id: int) -> dict:
    """Delete an expense record by id.

    Args:
        expense_id: The id of the expense to delete.

    Returns:
        A confirmation dict with the deleted id.

    Raises:
        ValueError: If no expense exists with the given id.
    """
    with get_connection() as conn:
        existing = conn.execute(
            "SELECT * FROM expenses WHERE id = ?", (expense_id,)
        ).fetchone()
        if existing is None:
            raise ValueError(f"No expense found with id {expense_id}.")

        conn.execute("DELETE FROM expenses WHERE id = ?", (expense_id,))

    return {"deleted_id": expense_id, "status": "deleted"}


@mcp.tool
def summarize_expenses(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    category: Optional[str] = None,
    group_by: str = "category",
) -> dict:
    """Summarize expenses with totals, optionally filtered and grouped.

    Args:
        start_date: Only include expenses on or after this date (YYYY-MM-DD).
        end_date: Only include expenses on or before this date (YYYY-MM-DD).
        category: Only include expenses matching this category exactly.
        group_by: How to group the breakdown: "category", "sub_category",
            or "date". Defaults to "category".

    Returns:
        A dict with the overall total, the count of matching expenses, and
        a breakdown list grouped by the requested field.

    Raises:
        ValueError: If group_by is not one of the supported values.
    """
    if group_by not in ("category", "sub_category", "date"):
        raise ValueError(
            'group_by must be one of "category", "sub_category", or "date".'
        )

    where_clause = "WHERE 1=1"
    params: list = []

    if start_date:
        where_clause += " AND date >= ?"
        params.append(start_date)
    if end_date:
        where_clause += " AND date <= ?"
        params.append(end_date)
    if category:
        where_clause += " AND category = ?"
        params.append(category)

    with get_connection() as conn:
        total_row = conn.execute(
            f"""
            SELECT COALESCE(SUM(amount), 0) AS total, COUNT(*) AS count
            FROM expenses
            {where_clause}
            """,
            params,
        ).fetchone()

        breakdown_rows = conn.execute(
            f"""
            SELECT {group_by} AS group_value,
                   COALESCE(SUM(amount), 0) AS total,
                   COUNT(*) AS count
            FROM expenses
            {where_clause}
            GROUP BY {group_by}
            ORDER BY total DESC
            """,
            params,
        ).fetchall()

    return {
        "total": total_row["total"],
        "count": total_row["count"],
        "group_by": group_by,
        "breakdown": [dict(row) for row in breakdown_rows],
    }


if __name__ == "__main__":
    mcp.run()

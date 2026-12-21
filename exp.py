
import streamlit as st
import pandas as pd
import sqlite3
import plotly.express as px
from datetime import date, datetime
import calendar

# -----------------------------------
# PAGE CONFIGURATION
# -----------------------------------

st.set_page_config(
    page_title="Expense Tracker Pro",
    page_icon="💰",
    layout="wide",
    initial_sidebar_state="expanded"
)

# -----------------------------------
# CUSTOM CSS
# -----------------------------------

st.markdown("""
<style>
.stApp {
    background-color: #F4F7FB;
}
[data-testid="stSidebar"] {
    background-color: #142238;
}
[data-testid="stSidebar"] * {
    color: white;
}
.main-title {
    font-size: 32px;
    font-weight: 800;
    color: #172D48;
}
.subtitle {
    color: #718096;
    font-size: 14px;
}
div[data-testid="stMetric"] {
    background: white;
    padding: 20px;
    border-radius: 14px;
    border: 1px solid #E4EAF2;
    box-shadow: 0 3px 10px rgba(0,0,0,0.04);
}
</style>
""", unsafe_allow_html=True)


# -----------------------------------
# DATABASE CONNECTION
# -----------------------------------

conn = sqlite3.connect("expenses.db", check_same_thread=False)
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS expenses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT,
    amount REAL,
    category TEXT,
    expense_date TEXT,
    payment_method TEXT
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS settings (
    setting_name TEXT PRIMARY KEY,
    setting_value REAL
)
""")

cursor.execute("""
INSERT OR IGNORE INTO settings
(setting_name, setting_value)
VALUES ('monthly_budget', 20000)
""")

conn.commit()


# -----------------------------------
# HELPER FUNCTIONS
# -----------------------------------

def get_budget():
    cursor.execute("""
        SELECT setting_value FROM settings
        WHERE setting_name = 'monthly_budget'
    """)
    return float(cursor.fetchone()[0])


def get_expenses():
    return pd.read_sql_query(
        "SELECT * FROM expenses ORDER BY expense_date DESC, id DESC",
        conn
    )


def save_expense(title, amount, category, expense_date, payment):
    cursor.execute("""
        INSERT INTO expenses
        (title, amount, category, expense_date, payment_method)
        VALUES (?, ?, ?, ?, ?)
    """, (
        title, amount, category,
        expense_date.isoformat(), payment
    ))
    conn.commit()


def get_monthly_spending():
    today = date.today()
    first_day = today.replace(day=1)

    cursor.execute("""
        SELECT COALESCE(SUM(amount), 0)
        FROM expenses
        WHERE expense_date BETWEEN ? AND ?
    """, (first_day.isoformat(), today.isoformat()))

    return float(cursor.fetchone()[0])


# -----------------------------------
# SIDEBAR
# -----------------------------------

st.sidebar.title("💰 Expense Tracker")
st.sidebar.caption("PERSONAL FINANCE MANAGER")

st.sidebar.markdown("---")

page = st.sidebar.radio(
    "NAVIGATION",
    [
        "🏠 Dashboard",
        "➕ Add Expense",
        "📜 Expense History",
        "💼 Budget Manager",
        "📊 Analytics"
    ]
)

st.sidebar.markdown("---")

st.sidebar.subheader("💡 Budget Overview")

budget = get_budget()
monthly_spent = get_monthly_spending()
monthly_remaining = budget - monthly_spent

if budget > 0:
    percentage = (monthly_spent / budget) * 100
else:
    percentage = 0

st.sidebar.progress(
    min(max(percentage / 100, 0.0), 1.0)
)

st.sidebar.write(f"Spent: ₹{monthly_spent:,.2f}")
st.sidebar.write(f"Budget: ₹{budget:,.2f}")

if percentage >= 100:
    st.sidebar.error("⚠️ Budget exceeded!")
elif percentage >= 80:
    st.sidebar.warning("⚠️ Budget almost exhausted!")
else:
    st.sidebar.success("You are within budget.")

st.sidebar.markdown("---")
st.sidebar.caption("Designed with Python & Streamlit")


# -----------------------------------
# DASHBOARD
# -----------------------------------

if page == "🏠 Dashboard":

    st.markdown(
        '<div class="main-title">Welcome to Your Dashboard 👋</div>',
        unsafe_allow_html=True
    )
    st.markdown(
        '<div class="subtitle">Track your money. Control your spending. Save more.</div>',
        unsafe_allow_html=True
    )

    st.write("")

    today = date.today()
    first_day = today.replace(day=1)

    df = get_expenses()

    # Current month expenses
    if not df.empty:
        df["expense_date"] = pd.to_datetime(df["expense_date"])

        current_month = df[
            (df["expense_date"].dt.month == today.month) &
            (df["expense_date"].dt.year == today.year)
        ]

        monthly_spent = current_month["amount"].sum()
    else:
        current_month = pd.DataFrame()
        monthly_spent = 0

    remaining = budget - monthly_spent
    percentage = (monthly_spent / budget * 100) if budget > 0 else 0

    # TOP METRICS
    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "💰 Monthly Budget",
        f"₹{budget:,.0f}"
    )

    col2.metric(
        "💸 Total Spent",
        f"₹{monthly_spent:,.0f}"
    )

    col3.metric(
        "🟢 Remaining",
        f"₹{remaining:,.0f}"
    )

    col4.metric(
        "📈 Budget Used",
        f"{percentage:.1f}%"
    )

    st.write("")

    # BUDGET WARNING
    if percentage >= 100:
        st.error(
            "🚨 Warning! You have exceeded your monthly budget. "
            "Please control your expenses."
        )
    elif percentage >= 80:
        st.warning(
            "⚠️ Warning! You have used 80% or more of your monthly budget."
        )
    else:
        st.success(
            "✅ Excellent! Your spending is within your monthly budget."
        )

    st.subheader("Monthly Budget Progress")

    st.progress(
        min(max(percentage / 100, 0.0), 1.0)
    )

    st.caption(
        f"₹{monthly_spent:,.2f} spent out of ₹{budget:,.2f}"
    )

    st.divider()

    # DATE RANGE FILTER
    st.subheader("📅 Spending Between Dates")

    date_col1, date_col2 = st.columns(2)

    with date_col1:
        start_date = st.date_input(
            "Start Date",
            value=first_day,
            key="dashboard_start"
        )

    with date_col2:
        end_date = st.date_input(
            "End Date",
            value=today,
            key="dashboard_end"
        )

    if start_date > end_date:
        st.error("Start date cannot be after end date.")
    else:
        if not df.empty:
            filtered = df[
                (df["expense_date"].dt.date >= start_date) &
                (df["expense_date"].dt.date <= end_date)
            ]
            range_spent = filtered["amount"].sum()
            transaction_count = len(filtered)
        else:
            filtered = pd.DataFrame()
            range_spent = 0
            transaction_count = 0

        c1, c2 = st.columns(2)

        c1.metric(
            "Total spent in selected period",
            f"₹{range_spent:,.2f}"
        )

        c2.metric(
            "Number of transactions",
            transaction_count
        )

        st.caption(
            "The remaining balance above is based on your current month's budget, "
            "not just the selected date range."
        )

    st.divider()

    # RECENT EXPENSES
    st.subheader("🕒 Recent Transactions")

    if not df.empty:
        recent = df.head(5).copy()
        recent["expense_date"] = recent["expense_date"].dt.strftime("%d-%m-%Y")

        st.dataframe(
            recent[
                ["title", "amount", "category",
                 "expense_date", "payment_method"]
            ],
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info("No expenses added yet. Start by adding your first expense!")


# -----------------------------------
# ADD EXPENSE
# -----------------------------------

elif page == "➕ Add Expense":

    st.title("➕ Add New Expense")
    st.caption("Record your spending and keep your finances organized.")

    categories = [
        "Food",
        "Travel",
        "Shopping",
        "Education",
        "Entertainment",
        "Bills",
        "Health",
        "Other"
    ]

    with st.form("expense_form"):

        title = st.text_input(
            "Expense Name",
            placeholder="Example: Lunch, Bus Ticket, Books"
        )

        amount = st.number_input(
            "Amount (₹)",
            min_value=0.01,
            value=100.0,
            step=10.0
        )

        category = st.selectbox(
            "Category",
            categories
        )

        expense_date = st.date_input(
            "Expense Date",
            value=date.today(),
            max_value=date.today()
        )

        payment = st.selectbox(
            "Payment Method",
            ["Cash", "UPI", "Debit Card", "Credit Card", "Bank Transfer"]
        )

        submitted = st.form_submit_button(
            "💾 Save Expense",
            use_container_width=True
        )

        if submitted:
            if not title.strip():
                st.error("Please enter an expense name.")
            else:
                save_expense(
                    title.strip(),
                    amount,
                    category,
                    expense_date,
                    payment
                )

                st.success("✅ Expense added successfully!")
                st.rerun()


# -----------------------------------
# EXPENSE HISTORY
# -----------------------------------

elif page == "📜 Expense History":

    st.title("📜 Expense History")
    st.caption("View, filter and manage all your transactions.")

    df = get_expenses()

    if not df.empty:

        df["expense_date"] = pd.to_datetime(df["expense_date"])

        categories = ["All"] + sorted(df["category"].unique().tolist())

        selected_category = st.selectbox(
            "Filter by Category",
            categories
        )

        if selected_category != "All":
            df = df[df["category"] == selected_category]

        min_date = df["expense_date"].min().date()
        max_date = df["expense_date"].max().date()

        date_range = st.date_input(
            "Filter by Date",
            value=(min_date, max_date),
            key="history_dates"
        )

        if isinstance(date_range, tuple) and len(date_range) == 2:
            start, end = date_range
            df = df[
                (df["expense_date"].dt.date >= start) &
                (df["expense_date"].dt.date <= end)
            ]

        st.metric(
            "Filtered Expenses",
            f"₹{df['amount'].sum():,.2f}"
        )

        display_df = df.copy()
        display_df["expense_date"] = (
            display_df["expense_date"].dt.strftime("%d-%m-%Y")
        )

        st.dataframe(
            display_df,
            use_container_width=True,
            hide_index=True
        )

        csv = df.to_csv(index=False).encode("utf-8")

        st.download_button(
            "⬇️ Download CSV",
            data=csv,
            file_name="expense_history.csv",
            mime="text/csv"
        )

        st.divider()
        st.subheader("🗑️ Delete an Expense")

        delete_id = st.selectbox(
            "Select Expense ID",
            df["id"].tolist()
        )

        if st.button("Delete Selected Expense", type="secondary"):
            cursor.execute(
                "DELETE FROM expenses WHERE id = ?",
                (int(delete_id),)
            )
            conn.commit()
            st.success("Expense deleted successfully.")
            st.rerun()

    else:
        st.info("Your expense history is empty.")


# -----------------------------------
# BUDGET MANAGER
# -----------------------------------

elif page == "💼 Budget Manager":

    st.title("💼 Monthly Budget Manager")
    st.caption("Set a spending limit and manage your monthly finances.")

    current_budget = get_budget()
    spent = get_monthly_spending()
    remaining = current_budget - spent

    st.metric("Current Monthly Budget", f"₹{current_budget:,.2f}")
    st.metric("Current Month Spending", f"₹{spent:,.2f}")
    st.metric("Remaining Budget", f"₹{remaining:,.2f}")

    st.divider()

    st.subheader("Update Monthly Budget")

    with st.form("budget_form"):

        new_budget = st.number_input(
            "Enter your monthly budget (₹)",
            min_value=1.0,
            value=float(current_budget),
            step=500.0
        )

        update = st.form_submit_button(
            "Update Budget",
            use_container_width=True
        )

        if update:
            cursor.execute("""
                UPDATE settings
                SET setting_value = ?
                WHERE setting_name = 'monthly_budget'
            """, (new_budget,))

            conn.commit()
            st.success("Monthly budget updated successfully!")
            st.rerun()

    st.divider()

    if current_budget > 0:
        used = spent / current_budget * 100
        st.subheader("Your Budget Status")
        st.progress(min(used / 100, 1.0))
        st.write(f"Budget utilization: {used:.1f}%")


# -----------------------------------
# ANALYTICS
# -----------------------------------

elif page == "📊 Analytics":

    st.title("📊 Expense Analytics")
    st.caption("Understand your spending patterns through charts.")

    df = get_expenses()

    if not df.empty:

        # CATEGORY CHART
        st.subheader("Category-wise Spending")

        category_data = (
            df.groupby("category")["amount"]
            .sum()
            .reset_index()
        )

        fig = px.pie(
            category_data,
            names="category",
            values="amount",
            hole=0.55,
            title="Where Does Your Money Go?"
        )

        st.plotly_chart(fig, use_container_width=True)

        # DAILY SPENDING CHART
        st.subheader("Daily Spending Analysis")

        daily = (
            df.groupby("expense_date")["amount"]
            .sum()
            .reset_index()
        )

        fig2 = px.bar(
            daily,
            x="expense_date",
            y="amount",
            title="Daily Expense Overview",
            labels={
                "expense_date": "Date",
                "amount": "Amount (₹)"
            }
        )

        st.plotly_chart(fig2, use_container_width=True)

        # PAYMENT METHOD CHART
        st.subheader("Payment Method Analysis")

        payment_data = (
            df.groupby("payment_method")["amount"]
            .sum()
            .reset_index()
        )

        fig3 = px.bar(
            payment_data,
            x="payment_method",
            y="amount",
            title="Spending by Payment Method",
            color="payment_method"
        )

        st.plotly_chart(fig3, use_container_width=True)

        # HIGHEST EXPENSE
        highest = df.loc[df["amount"].idxmax()]

        st.divider()
        st.subheader("⭐ Highest Expense")

        st.write(f"**Expense:** {highest['title']}")
        st.write(f"**Amount:** ₹{highest['amount']:,.2f}")
        st.write(f"**Category:** {highest['category']}")

    else:
        st.info("Add some expenses to see your analytics.")


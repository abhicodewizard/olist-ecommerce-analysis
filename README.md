# Olist E-Commerce Analysis

End-to-end analysis of a real Brazilian e-commerce dataset (Olist) using Python (Pandas), SQL (SQLite) and Power BI. I'm building this in public and sharing a daily update on LinkedIn.

## Questions I want to answer
1. Where does the business make its money?
2. Which customers come back, and which never do?
3. Why do some orders get bad reviews?

## Dashboard
A 3-page Power BI dashboard built on top of the SQL results: sales overview, customers, and delivery and reviews. All headline numbers were checked against the SQL results and match.

![Sales overview](dashboard/page1_sales.png)
![Customers](dashboard/page2_customers.png)
![Delivery and reviews](dashboard/page3_delivery_reviews.png)

The DAX measures are in `olist_measures.dax` and the colour theme is in `olist_theme.json`.

## Dataset
Brazilian E-Commerce Public Dataset by Olist, available on Kaggle (search for the name). It has 9 linked tables: customers, orders, order items, payments, reviews, products, sellers, geolocation and a category translation table. The raw data is not included in this repo. Download it from Kaggle and put it in a folder on your computer.

## Tools
Python (Pandas), SQL (SQLite), Power BI (DAX)

## Scripts
- `day2_explore_olist.py`: explores all CSV files (rows, columns, missing values, duplicates)
- `day3_clean_olist.py`: cleans the data and saves cleaned files
- `day4_sql_olist.py`: loads the data into a SQLite database and checks table relationships
- `day5_revenue_olist.py`: revenue analysis by month, category and state. Results are saved as CSV files (overall, revenue_by_month, revenue_by_category, revenue_by_state)
- `day6_customers_olist.py`: customer analysis, repeat vs one-time buyers. Results are saved as CSV files (repeat_vs_onetime, orders_per_customer, days_to_second_order)
- `day7_delivery_olist.py`: delivery time and late deliveries, overall, by state and by month. Results are saved as CSV files (overall_delivery, delivery_time_buckets, delivery_by_state, delivery_by_month)
- `day8_reviews_olist.py`: review scores vs late delivery, delivery time and state. Results are saved as CSV files (score_distribution, late_vs_on_time, score_by_lateness, score_by_delivery_time, score_by_state)
- `day9_export_powerbi.py`: exports three clean tables (orders, order_items, dim_date) from the database for the Power BI model

To run a script, change the folder path at the top of the file to the folder on your computer where the dataset is saved, then run it with Python. Run them in order, Day 2 to Day 9.

## Progress and findings

### Day 2: exploring the data
- 99,441 orders placed between September 2016 and October 2018
- The geolocation file has 1,000,163 rows, and 261,831 are exact duplicates
- In the reviews table, 58.7% of comments and 88.3% of titles are empty
- 610 products have no category, and 2,965 orders have no delivery date

### Day 3: cleaning
- Removed the geolocation duplicates (1,000,163 rows down to 738,332)
- Converted the order date columns to datetime format
- Of the 2,965 orders with no delivery date, only 8 are marked "delivered". The rest are shipped, canceled, unavailable or still processing, so they were kept
- Median delivery time is 10.2 days (average 12.6), and 8.1% of orders arrived after the estimated date
- Average review score is 4.09

### Day 4: SQL database
- No orphan rows: every order has a customer, and every item has an order, product and seller
- 775 orders have no items (mostly "unavailable" and "canceled")
- 96,096 unique customers out of 99,441 customer IDs
- 547 orders have more than one review and 2,961 orders have more than one payment row, so these tables are aggregated before joining to avoid inflated revenue

### Day 5: revenue
Delivered orders only, item price only (freight not included).
- 96,478 delivered orders, about 13.2 million in revenue, average order value 137.04
- Top categories: health_beauty (9.3%), watches_gifts (8.8%), bed_bath_table (7.7%). The top 5 make up 39.7% of revenue
- Sao Paulo (SP) is 38.3% of revenue. SP, RJ and MG together are 63.3%
- Best month: November 2017 (7,289 orders, 987,765 revenue)
- Monthly, category and state totals all add up to the same number

### Day 6: customers
Delivered orders only. Each person is counted once using their unique customer ID.
- 93,358 customers had at least one delivered order
- 97.0% bought only once. 2,801 customers (3.0%) placed a second order
- Repeat customers placed 2.11 orders on average. Most stopped at 2 (2,573 customers) and 19 placed 5 or more. The most orders from one person was 15
- Revenue per customer: 260.05 for repeat customers vs 137.96 for one-time buyers. Average order value: 123.02 vs 137.96
- Repeat customers bring 5.5% of revenue and one-time buyers 94.5%
- Median time to the second order is 29 days. 50.4% of repeat customers ordered again within 30 days and 68.1% within 90 days
- 30.5% placed the second order within a day of the first. Still to check whether these are real second purchases or one shopping trip split into two orders

### Day 7: delivery
Delivered orders that have a delivery date (96,470 orders). Late means delivered after the estimated date.
- Median delivery time is 10.2 days (average 12.6). 27.0% arrived within 7 days, 68.7% within 14 days, and 4.7% took more than 30 days
- Median estimated delivery time is 23.2 days
- 8.1% of orders (7,826) arrived late. The median late order was 5.8 days late
- States with at least 100 orders (24 states): SP is fastest (median 7.2 days). AM is slowest (25.9 days) but only 4.1% of its orders were late. AL has the highest late share (23.9%), then MA (19.7%) and PI (16.0%)
- Worst months by late share: March 2018 (21.4%), February 2018 (16.0%), November 2017 (14.3%). Best: June 2018 (1.4%)

### Day 8: reviews
Delivered orders with a delivery date and a review (95,824 orders). Some orders have more than one review, so only the most recent review of each order is used.
- Average review score is 4.16. 59.2% of orders got 5 stars and 9.8% got 1 star
- On-time orders: average score 4.29, 6.6% gave 1 star. Late orders: average score 2.57, 46.2% gave 1 star
- Score by how late: 1 to 3 days late 3.77, 4 to 7 days 2.32, 8 to 14 days 1.74, more than 14 days 1.71
- Score by delivery time: up to 7 days 4.42, more than 30 days 2.25
- Lowest average scores by state (at least 100 reviewed orders): MA (3.83), AL (3.85), PA (3.91). Highest: SP (4.25)
- Late deliveries and bad reviews go together. This does not prove lateness is the only cause

### Day 9: Power BI dashboard
- Exported orders, order items and a calendar table from the database and built a Power BI model with two relationships (orders to order items, calendar to orders)
- Built the DAX measures in `olist_measures.dax` (revenue, orders, average order value, customers, repeat customers, late %, median delivery days, average review score, 1-star %)
- Three pages: sales overview, customers, and delivery and reviews
- Dashboard cards match the SQL results: revenue 13.22M, 96,478 delivered orders, average order value 137.04, 8.1% late, median delivery 10.2 days, average review score 4.16

## Planned next steps
- Check the orders placed within a day of the first order
- Final findings and recommendations

## Author
Abhishek Kumar

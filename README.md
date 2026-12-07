# Olist E-Commerce Analysis

End-to-end analysis of a real Brazilian e-commerce dataset (Olist) using Python (Pandas), SQL (SQLite) and Power BI. I'm building this in public and sharing a daily update on LinkedIn.

## Questions I want to answer
1. Where does the business make its money?
2. Which customers come back, and which never do?
3. Why do some orders get bad reviews?

## Dataset
Brazilian E-Commerce Public Dataset by Olist, available on Kaggle (search for the name). It has 9 linked tables: customers, orders, order items, payments, reviews, products, sellers, geolocation and a category translation table. The raw data is not included in this repo. Download it from Kaggle and put it in a folder on your computer.

## Tools
Python (Pandas), SQL (SQLite), Power BI

## Scripts
- `day2_explore_olist.py`: explores all CSV files (rows, columns, missing values, duplicates)
- `day3_clean_olist.py`: cleans the data and saves cleaned files
- `day4_sql_olist.py`: loads the data into a SQLite database and checks table relationships
- `day5_revenue_olist.py`: revenue analysis by month, category and state. Results are saved as CSV files (overall, revenue_by_month, revenue_by_category, revenue_by_state)

To run a script, change the folder path at the top of the file to the folder on your computer where the dataset is saved, then run it with Python. Run them in order, Day 2 to Day 5.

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

## Planned next steps
- Customer analysis: repeat vs one-time buyers
- Delivery analysis: late deliveries and delivery time
- Reviews analysis: how delays affect ratings
- Power BI dashboard
- Final findings and recommendations

## Author
Abhishek Kumar

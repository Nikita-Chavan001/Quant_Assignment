# Quant_Assignment

# Live Crypto Analytics Dashboard

## About the Project

This project was built as part of a quantitative developer hiring assignment. The aim was to create a **simple, clear, and stable real-time analytics dashboard** using live crypto market data, while focusing on correct statistical reasoning rather than overcomplicating the solution.

The dashboard tracks **BTCUSDT** and **ETHUSDT** prices, computes a spread between them, and uses a rolling Z-score to identify unusual movements.

---

## What This Application Does?

* Fetches **live BTC and ETH prices** from Binance
* Updates automatically every second
* Displays:

  * BTC price chart
  * ETH price chart
  * Spread chart (BTC − ETH)
  * Z-score chart of the spread
* Highlights abnormal conditions using **Z-score based alerts**
* Allows exporting all collected data as a **CSV file**

The focus is on **clarity, correctness, and explainability**.

---

## How the Logic Works 

### 1. Price Collection

The app continuously fetches the latest BTC and ETH prices and stores them in memory during runtime.

### 2. Spread

The spread is calculated as:

```
Spread = BTC Price − ETH Price
```

This helps observe the relative movement between the two assets instead of looking at prices independently.

### 3. Rolling Z-Score

To understand whether the current spread is normal or extreme, a rolling Z-score is calculated:

```
Z = (Spread − Rolling Mean) / Rolling Standard Deviation
```

* A warm-up period is required before the Z-score appears
* This is expected behavior and avoids misleading signals

### 4. Alerts

* If the Z-score crosses the chosen threshold, it is highlighted on the chart
* Alert points are marked in **red** for better visibility

---

## Why I Designed It This Way

* I kept the model **simple and stable** to avoid unnecessary complexity
* Z-score was chosen because it is easy to interpret and commonly used in quantitative analysis
* Charts are built using **Altair** to ensure clear, non-blurry visuals
* Advanced models were intentionally not forced into the final version to maintain reliability

---

## Tech Stack Used

* Python
* Streamlit
* Pandas & NumPy
* Altair (for visualization)
* Binance public REST API

---

## How to Run the Project

1. Install required libraries:

```bash
pip install streamlit requests pandas numpy altair streamlit-autorefresh
```

2. Run the app:

```bash
streamlit run app.py
```

---

## Possible Improvements (Future Scope)

If extended further, the following could be added:

* Dynamic hedge ratio estimation
* Backtesting of mean-reversion strategies
* Support for more trading pairs
* Persistence of historical data

These were not included in the final submission to keep the solution focused and robust.

---

## Final Note

This project is intended to demonstrate **practical quantitative thinking**, clean implementation, and the ability to explain signals clearly. The emphasis is on building something correct and understandable rather than overly complex.

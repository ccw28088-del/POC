import yfinance as yf
import pandas as pd
from datetime import datetime, timedelta
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import threading
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import requests

class StockAnalyzerGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Stock Price Analyzer - Professional Edition")
        self.root.geometry("1900x1100")
        self.root.configure(bg='#f0f0f0')
        
        # Finnhub API Key
        self.finnhub_api_key = "d657a39r01qppnmrkf50d657a39r01qppnmrkf5g"
        self.finnhub_base_url = "https://finnhub.io/api/v1"
        
        self.results = []
        self.stock_list = []
        self.selected_ticker = None
        self.current_chart_data = None
        self.current_timeframe = "1d"
        
        self.create_widgets()
        
    def create_widgets(self):
        """Create GUI widgets"""
        
        # Top frame
        top_frame = ttk.Frame(self.root, padding="10")
        top_frame.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Label(top_frame, text="Stock Ticker:", font=("Arial", 10, "bold")).pack(side=tk.LEFT, padx=5)
        
        self.ticker_entry = ttk.Entry(top_frame, width=15, font=("Arial", 10))
        self.ticker_entry.pack(side=tk.LEFT, padx=5)
        self.ticker_entry.bind('<Return>', lambda e: self.add_stock())
        
        ttk.Button(top_frame, text="Add Stock", command=self.add_stock).pack(side=tk.LEFT, padx=5)
        ttk.Button(top_frame, text="Analyze", command=self.analyze_stocks_threaded).pack(side=tk.LEFT, padx=10)
        ttk.Button(top_frame, text="Refresh", command=self.refresh_data_threaded).pack(side=tk.LEFT, padx=5)
        ttk.Button(top_frame, text="Clear All", command=self.clear_all).pack(side=tk.LEFT, padx=5)
        
        # Main content
        main_frame = ttk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Left - Stock list
        left_frame = ttk.Frame(main_frame)
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=False, padx=(0, 10))
        
        ttk.Label(left_frame, text="Stock List:", font=("Arial", 11, "bold")).pack(anchor=tk.W)
        
        list_frame = ttk.Frame(left_frame)
        list_frame.pack(fill=tk.BOTH, expand=True)
        
        scrollbar = ttk.Scrollbar(list_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.stock_listbox = tk.Listbox(list_frame, yscrollcommand=scrollbar.set, font=("Arial", 10), height=20, width=20)
        self.stock_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.stock_listbox.bind('<<ListboxSelect>>', self.on_stock_selected)
        scrollbar.config(command=self.stock_listbox.yview)
        
        button_frame = ttk.Frame(left_frame)
        button_frame.pack(fill=tk.X, pady=5)
        ttk.Button(button_frame, text="Remove", command=self.remove_stock).pack(side=tk.LEFT, padx=2)
        ttk.Button(button_frame, text="Clear", command=self.clear_list).pack(side=tk.LEFT, padx=2)
        
        # Right - Tabs
        right_frame = ttk.Frame(main_frame)
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        
        self.notebook = ttk.Notebook(right_frame)
        self.notebook.pack(fill=tk.BOTH, expand=True)
        
        # Overview Tab
        self.overview_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.overview_frame, text="Overview")
        self.create_overview_tab()
        
        # Charts Tab
        self.charts_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.charts_frame, text="Charts")
        self.create_charts_tab()
        
        # Technicals Tab
        self.technicals_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.technicals_frame, text="Technicals")
        self.create_technicals_tab()
        
        # Options Tab (Combined Calls & Puts)
        self.options_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.options_frame, text="Options")
        self.create_options_tab()
        
        # Status bar
        self.status_var = tk.StringVar(value="Ready")
        status_bar = ttk.Label(self.root, textvariable=self.status_var, relief=tk.SUNKEN, font=("Arial", 9))
        status_bar.pack(fill=tk.X, padx=5, pady=5)
    
    def create_overview_tab(self):
        """Create Overview tab"""
        canvas = tk.Canvas(self.overview_frame, bg='white')
        scrollbar = ttk.Scrollbar(self.overview_frame, orient="vertical", command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas)
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        # Price section
        price_frame = ttk.LabelFrame(scrollable_frame, text="Current Quote", padding="15")
        price_frame.pack(fill=tk.X, padx=10, pady=10)
        
        top_price_frame = ttk.Frame(price_frame)
        top_price_frame.pack(fill=tk.X)
        
        self.ticker_label = ttk.Label(top_price_frame, text="Select a stock", font=("Arial", 14, "bold"))
        self.ticker_label.pack(side=tk.LEFT, padx=5)
        
        self.price_label = ttk.Label(top_price_frame, text="$0.00", font=("Arial", 28, "bold"))
        self.price_label.pack(side=tk.LEFT, padx=20)
        
        self.change_label = ttk.Label(top_price_frame, text="", font=("Arial", 16, "bold"))
        self.change_label.pack(side=tk.LEFT, padx=10)
        
        self.change_pct_label = ttk.Label(top_price_frame, text="", font=("Arial", 16, "bold"))
        self.change_pct_label.pack(side=tk.LEFT, padx=10)
        
        ttk.Separator(price_frame, orient='horizontal').pack(fill=tk.X, pady=10)
        
        metrics_frame = ttk.Frame(price_frame)
        metrics_frame.pack(fill=tk.BOTH, expand=True)
        
        self.quote_metrics = {}
        metrics = ['Open', 'High', 'Low', 'Volume', 'Avg Volume', '52 Week High', '52 Week Low', 'Market Cap', 'P/E Ratio', 'Dividend']
        
        for i, metric in enumerate(metrics):
            row = i // 2
            col = i % 2
            
            metric_frame = ttk.Frame(metrics_frame)
            metric_frame.grid(row=row, column=col, padx=10, pady=5, sticky=tk.W)
            
            ttk.Label(metric_frame, text=metric + ":", font=("Arial", 9, "bold")).pack(side=tk.LEFT)
            value_label = ttk.Label(metric_frame, text="N/A", font=("Arial", 9))
            value_label.pack(side=tk.LEFT, padx=10)
            
            self.quote_metrics[metric] = value_label
        
        # Company Info
        company_frame = ttk.LabelFrame(scrollable_frame, text="Company Information", padding="15")
        company_frame.pack(fill=tk.X, padx=10, pady=10)
        
        self.fundamentals_metrics = {}
        company_metrics = ['Sector', 'Industry', 'Beta', 'EPS', 'P/B Ratio', 'ROE']
        
        for i, metric in enumerate(company_metrics):
            row = i // 2
            col = i % 2
            
            metric_frame = ttk.Frame(company_frame)
            metric_frame.grid(row=row, column=col, padx=10, pady=5, sticky=tk.W)
            
            ttk.Label(metric_frame, text=metric + ":", font=("Arial", 9, "bold")).pack(side=tk.LEFT)
            value_label = ttk.Label(metric_frame, text="N/A", font=("Arial", 9))
            value_label.pack(side=tk.LEFT, padx=10)
            
            self.fundamentals_metrics[metric] = value_label
        
        # Earnings Section - Yahoo Finance
        earnings_frame = ttk.LabelFrame(scrollable_frame, text="Earnings History (Yahoo Finance)", padding="15")
        earnings_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Earnings info text
        self.earnings_info_text = tk.Text(earnings_frame, font=("Arial", 8), height=12, wrap=tk.WORD)
        self.earnings_info_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5, pady=5)
        self.earnings_info_text.config(state=tk.DISABLED)
        
        # News section
        news_frame = ttk.LabelFrame(scrollable_frame, text="Latest News (Finnhub)", padding="15")
        news_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        news_scrollbar = ttk.Scrollbar(news_frame)
        news_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.news_text = tk.Text(news_frame, yscrollcommand=news_scrollbar.set, font=("Arial", 9), height=15, wrap=tk.WORD)
        self.news_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        news_scrollbar.config(command=self.news_text.yview)
        self.news_text.config(state=tk.DISABLED)
        
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
    
    def create_charts_tab(self):
        """Create Charts tab"""
        controls_frame = ttk.Frame(self.charts_frame)
        controls_frame.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Label(controls_frame, text="Chart Type:", font=("Arial", 10, "bold")).pack(side=tk.LEFT, padx=5)
        
        self.chart_type_var = tk.StringVar(value="candlestick")
        ttk.Combobox(controls_frame, textvariable=self.chart_type_var, 
                    values=["Candlestick", "Line", "OHLC"], 
                    state="readonly", width=12, font=("Arial", 10)).pack(side=tk.LEFT, padx=5)
        
        ttk.Label(controls_frame, text="Timeframe:", font=("Arial", 10, "bold")).pack(side=tk.LEFT, padx=5)
        
        self.timeframe_var = tk.StringVar(value="1d")
        timeframes = [("1D", "1d"), ("5D", "5d"), ("1M", "1mo"), ("3M", "3mo"), ("6M", "6mo"), ("1Y", "1y"), ("2Y", "2y"), ("3Y", "3y"), ("5Y", "5y")]
        
        self.timeframe_buttons = {}
        for label, value in timeframes:
            btn = ttk.Button(controls_frame, text=label, 
                            command=lambda v=value: self.on_timeframe_selected(v))
            btn.pack(side=tk.LEFT, padx=2)
            self.timeframe_buttons[value] = btn
        
        self.update_timeframe_buttons("1d")
        
        self.chart_canvas_frame = ttk.Frame(self.charts_frame)
        self.chart_canvas_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        self.chart_label = ttk.Label(self.chart_canvas_frame, text="Select a stock to view chart", 
                                     font=("Arial", 10), foreground="gray")
        self.chart_label.pack(expand=True)
    
    def create_technicals_tab(self):
        """Create Technicals tab"""
        controls_frame = ttk.Frame(self.technicals_frame)
        controls_frame.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Label(controls_frame, text="Indicators:", font=("Arial", 10, "bold")).pack(side=tk.LEFT, padx=5)
        
        self.ma_20_var = tk.BooleanVar(value=True)
        self.ma_50_var = tk.BooleanVar(value=True)
        self.ma_200_var = tk.BooleanVar(value=False)
        self.bb_var = tk.BooleanVar(value=False)
        self.rsi_var = tk.BooleanVar(value=False)
        self.macd_var = tk.BooleanVar(value=False)
        
        ttk.Checkbutton(controls_frame, text="MA 20", variable=self.ma_20_var).pack(side=tk.LEFT, padx=2)
        ttk.Checkbutton(controls_frame, text="MA 50", variable=self.ma_50_var).pack(side=tk.LEFT, padx=2)
        ttk.Checkbutton(controls_frame, text="MA 200", variable=self.ma_200_var).pack(side=tk.LEFT, padx=2)
        ttk.Checkbutton(controls_frame, text="BB", variable=self.bb_var).pack(side=tk.LEFT, padx=2)
        ttk.Checkbutton(controls_frame, text="RSI", variable=self.rsi_var).pack(side=tk.LEFT, padx=2)
        ttk.Checkbutton(controls_frame, text="MACD", variable=self.macd_var).pack(side=tk.LEFT, padx=2)
        
        ttk.Button(controls_frame, text="Load Chart", command=self.load_technical_chart).pack(side=tk.LEFT, padx=10)
        
        self.technical_canvas_frame = ttk.Frame(self.technicals_frame)
        self.technical_canvas_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        self.technical_label = ttk.Label(self.technical_canvas_frame, text="Select stock and click 'Load Chart'", 
                                        font=("Arial", 10), foreground="gray")
        self.technical_label.pack(expand=True)
    
    def create_options_tab(self):
        """Create Options tab (Combined Calls & Puts)"""
        controls_frame = ttk.Frame(self.options_frame)
        controls_frame.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Label(controls_frame, text="Expiration Date:", font=("Arial", 10, "bold")).pack(side=tk.LEFT, padx=5)
        
        self.options_expiry_var = tk.StringVar(value="")
        self.options_expiry_combo = ttk.Combobox(controls_frame, textvariable=self.options_expiry_var, 
                                                 state="readonly", width=15, font=("Arial", 10))
        self.options_expiry_combo.pack(side=tk.LEFT, padx=5)
        self.options_expiry_combo.bind('<<ComboboxSelected>>', lambda e: self.load_options_data())
        
        ttk.Button(controls_frame, text="Refresh", command=self.load_options_data).pack(side=tk.LEFT, padx=10)
        
        # Main container for side-by-side layout
        self.options_container = ttk.Frame(self.options_frame)
        self.options_container.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Left side - Calls
        calls_frame = ttk.LabelFrame(self.options_container, text="CALL OPTIONS", padding="10")
        calls_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 5))
        
        self.calls_canvas_frame = ttk.Frame(calls_frame)
        self.calls_canvas_frame.pack(fill=tk.BOTH, expand=True)
        
        self.calls_label = ttk.Label(self.calls_canvas_frame, text="Select expiration date", 
                                     font=("Arial", 9), foreground="gray")
        self.calls_label.pack(expand=True)
        
        # Right side - Puts
        puts_frame = ttk.LabelFrame(self.options_container, text="PUT OPTIONS", padding="10")
        puts_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(5, 0))
        
        self.puts_canvas_frame = ttk.Frame(puts_frame)
        self.puts_canvas_frame.pack(fill=tk.BOTH, expand=True)
        
        self.puts_label = ttk.Label(self.puts_canvas_frame, text="Select expiration date", 
                                    font=("Arial", 9), foreground="gray")
        self.puts_label.pack(expand=True)
    
    def add_stock(self):
        """Add stock to list"""
        ticker = self.ticker_entry.get().upper().strip()
        
        if not ticker:
            messagebox.showwarning("Input Error", "Please enter a ticker")
            return
        
        if ticker in self.stock_list:
            messagebox.showwarning("Duplicate", f"{ticker} already in list")
            return
        
        self.stock_list.append(ticker)
        self.stock_listbox.insert(tk.END, ticker)
        self.ticker_entry.delete(0, tk.END)
        self.status_var.set(f"Added {ticker}")
    
    def remove_stock(self):
        """Remove stock from list"""
        selection = self.stock_listbox.curselection()
        if not selection:
            messagebox.showwarning("Error", "Select a stock to remove")
            return
        
        index = selection[0]
        ticker = self.stock_list[index]
        self.stock_list.pop(index)
        self.stock_listbox.delete(index)
    
    def clear_list(self):
        """Clear stock list"""
        if messagebox.askyesno("Confirm", "Clear all?"):
            self.stock_list.clear()
            self.stock_listbox.delete(0, tk.END)
    
    def clear_all(self):
        """Clear everything"""
        if messagebox.askyesno("Confirm", "Clear all data?"):
            self.stock_list.clear()
            self.stock_listbox.delete(0, tk.END)
            self.results.clear()
    
    def on_stock_selected(self, event):
        """Handle stock selection"""
        selection = self.stock_listbox.curselection()
        if selection:
            index = selection[0]
            self.selected_ticker = self.stock_list[index]
            self.current_timeframe = "1d"
            self.display_overview_data(self.selected_ticker)
            self.on_timeframe_selected("1d")
            
            # Load options data
            thread = threading.Thread(target=self.load_options_expirations, args=(self.selected_ticker,))
            thread.daemon = True
            thread.start()
    
    def on_timeframe_selected(self, timeframe):
        """Handle timeframe selection"""
        self.timeframe_var.set(timeframe)
        self.current_timeframe = timeframe
        self.update_timeframe_buttons(timeframe)
        
        if self.selected_ticker:
            thread = threading.Thread(target=self.display_chart, args=(self.selected_ticker, timeframe))
            thread.daemon = True
            thread.start()
    
    def update_timeframe_buttons(self, selected):
        """Update button styling"""
        for timeframe, btn in self.timeframe_buttons.items():
            if timeframe == selected:
                btn.configure(style="Accent.TButton")
            else:
                btn.configure(style="TButton")
    
    def get_stock_data(self, ticker, period="1y"):
        """Fetch stock data"""
        try:
            stock = yf.Ticker(ticker)
            hist = stock.history(period=period)
            
            if len(hist) == 0:
                return None
            
            current_price = hist['Close'].iloc[-1]
            prev_close = hist['Close'].iloc[-2] if len(hist) > 1 else current_price
            info = stock.info
            
            return {
                'ticker': ticker,
                'history': hist,
                'current_price': current_price,
                'change': current_price - prev_close,
                'change_pct': ((current_price - prev_close) / prev_close * 100) if prev_close != 0 else 0,
                'info': info,
                'intraday_high': hist['High'].iloc[-1],
                'intraday_low': hist['Low'].iloc[-1],
                'volume': hist['Volume'].iloc[-1],
                'high_52w': hist['High'].max(),
                'low_52w': hist['Low'].min(),
            }
        except Exception as e:
            print(f"Error: {e}")
            return None
    
    def get_intraday_data(self, ticker):
        """Fetch 1-minute intraday data 9:30 AM - 4:00 PM ET"""
        try:
            hist = yf.download(ticker, period="1d", interval="1m", progress=False)
            if len(hist) == 0:
                return None
            
            hist_market = hist.between_time('09:30', '16:00')
            return hist_market if len(hist_market) > 0 else None
        except Exception as e:
            print(f"Intraday error: {e}")
            return None
    
    def fetch_finnhub_news(self, ticker):
        """Fetch news from Finnhub API"""
        try:
            url = f"{self.finnhub_base_url}/company-news"
            params = {
                'symbol': ticker,
                'from': (datetime.now() - timedelta(days=7)).strftime('%Y-%m-%d'),
                'to': datetime.now().strftime('%Y-%m-%d'),
                'token': self.finnhub_api_key
            }
            
            response = requests.get(url, params=params)
            
            if response.status_code == 200:
                news_data = response.json()
                return news_data
            else:
                print(f"Finnhub API Error: {response.status_code}")
                return []
        except Exception as e:
            print(f"Error fetching Finnhub news: {e}")
            return []
    
    def get_earnings_dates_yahoo(self, ticker):
        """Get earnings dates from Yahoo Finance"""
        try:
            stock = yf.Ticker(ticker)
            
            # Get earnings dates from calendar if available
            try:
                earnings_dates = stock.calendar
                if earnings_dates is not None:
                    return earnings_dates
            except:
                pass
            
            # Fallback: Extract from quarterly financials
            try:
                quarterly_financials = stock.quarterly_financials
                if quarterly_financials is not None and len(quarterly_financials.columns) > 0:
                    # Return the dates of quarterly reports
                    dates = quarterly_financials.columns.tolist()
                    return dates
            except:
                pass
            
            return None
        except Exception as e:
            print(f"Error getting Yahoo earnings: {e}")
            return None
    
    def get_options_chain(self, ticker):
        """Get options chain for stock"""
        try:
            stock = yf.Ticker(ticker)
            return stock.options
        except Exception as e:
            print(f"Error getting options: {e}")
            return []
    
    def get_options_data(self, ticker, expiry):
        """Get options data for specific expiration"""
        try:
            stock = yf.Ticker(ticker)
            opt_chain = stock.option_chain(expiry)
            return {
                'calls': opt_chain.calls,
                'puts': opt_chain.puts
            }
        except Exception as e:
            print(f"Error getting options data: {e}")
            return None
    
    def load_options_expirations(self, ticker):
        """Load available options expirations"""
        try:
            expirations = self.get_options_chain(ticker)
            
            if expirations:
                self.options_expiry_combo['values'] = expirations
                if expirations:
                    self.options_expiry_var.set(expirations[0])
        except Exception as e:
            print(f"Error loading options expirations: {e}")
    
    def load_options_data(self):
        """Load and display options data for both calls and puts"""
        if not self.selected_ticker or not self.options_expiry_var.get():
            return
        
        thread = threading.Thread(target=self.display_options_data_side_by_side)
        thread.daemon = True
        thread.start()
    
    def display_options_data_side_by_side(self):
        """Display call and put options side by side"""
        if not self.selected_ticker:
            return
        
        expiry = self.options_expiry_var.get()
        options_data = self.get_options_data(self.selected_ticker, expiry)
        
        if not options_data:
            return
        
        # Display calls on the left
        self.display_options_table(self.calls_canvas_frame, options_data['calls'], 
                                   "CALL OPTIONS", expiry, is_calls=True)
        
        # Display puts on the right
        self.display_options_table(self.puts_canvas_frame, options_data['puts'], 
                                   "PUT OPTIONS", expiry, is_calls=False)
    
    def display_options_table(self, parent_frame, data, title, expiry, is_calls=True):
        """Display options table in the specified frame"""
        
        # Clear previous
        for widget in parent_frame.winfo_children():
            widget.destroy()
        
        # Create frame for table
        table_frame = ttk.Frame(parent_frame)
        table_frame.pack(fill=tk.BOTH, expand=True)
        
        # Create scrollbars
        canvas = tk.Canvas(table_frame, bg='white')
        h_scrollbar = ttk.Scrollbar(table_frame, orient=tk.HORIZONTAL, command=canvas.xview)
        v_scrollbar = ttk.Scrollbar(table_frame, orient=tk.VERTICAL, command=canvas.yview)
        
        scrollable_frame = ttk.Frame(canvas)
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=v_scrollbar.set, xscrollcommand=h_scrollbar.set)
        
        # Create table header
        headers = ['Strike', 'Bid', 'Ask', 'Last', 'Volume', 'Open Int', 'IV']
        for col, header in enumerate(headers):
            label = ttk.Label(scrollable_frame, text=header, font=("Arial", 8, "bold"), 
                            relief=tk.RIDGE, width=12)
            label.grid(row=0, column=col, sticky=tk.EW, padx=2, pady=3)
        
        # Add data rows
        for row, (idx, option) in enumerate(data.iterrows(), 1):
            if row > 20:  # Limit to 20 rows
                break
            
            strike = f"${option['strike']:.2f}"
            bid = f"${option['bid']:.2f}" if option['bid'] > 0 else "—"
            ask = f"${option['ask']:.2f}" if option['ask'] > 0 else "—"
            last = f"${option['lastPrice']:.2f}" if option['lastPrice'] > 0 else "—"
            volume = int(option['volume']) if option['volume'] > 0 else "0"
            openint = int(option['openInterest']) if option['openInterest'] > 0 else "0"
            iv = f"{option['impliedVolatility']:.1%}" if option['impliedVolatility'] > 0 else "—"
            
            data_row = [strike, bid, ask, last, volume, openint, iv]
            
            # Alternate row colors for better readability
            bg_color = '#f0f0f0' if row % 2 == 0 else 'white'
            
            for col, value in enumerate(data_row):
                label = ttk.Label(scrollable_frame, text=str(value), font=("Arial", 7),
                                background=bg_color, width=12)
                label.grid(row=row, column=col, sticky=tk.EW, padx=2, pady=1)
        
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        v_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        h_scrollbar.pack(side=tk.BOTTOM, fill=tk.X)
        
        self.status_var.set(f"Options loaded - {title} | Expiration: {expiry}")
    
    def analyze_stocks_threaded(self):
        """Run analysis in thread"""
        if not self.stock_list:
            messagebox.showwarning("Error", "Add at least one stock")
            return
        
        thread = threading.Thread(target=self.analyze_stocks)
        thread.daemon = True
        thread.start()
    
    def refresh_data_threaded(self):
        """Refresh data in thread"""
        if not self.results:
            messagebox.showwarning("Error", "Analyze stocks first")
            return
        
        thread = threading.Thread(target=self.refresh_data)
        thread.daemon = True
        thread.start()
    
    def analyze_stocks(self):
        """Analyze all stocks"""
        self.results.clear()
        self.status_var.set(f"Analyzing {len(self.stock_list)} stocks...")
        self.root.update()
        
        for ticker in self.stock_list:
            self.status_var.set(f"Analyzing {ticker}...")
            self.root.update()
            
            data = self.get_stock_data(ticker, "2y")
            if data:
                self.results.append(data)
        
        self.status_var.set("Analysis complete")
    
    def refresh_data(self):
        """Refresh data"""
        self.status_var.set("Refreshing...")
        self.root.update()
        
        self.results.clear()
        
        for ticker in self.stock_list:
            self.status_var.set(f"Refreshing {ticker}...")
            self.root.update()
            
            data = self.get_stock_data(ticker, "2y")
            if data:
                self.results.append(data)
        
        if self.selected_ticker:
            self.display_overview_data(self.selected_ticker)
            self.on_timeframe_selected(self.current_timeframe)
        
        self.status_var.set("Refresh complete")
    
    def display_overview_data(self, ticker):
        """Display overview data"""
        result = None
        for r in self.results:
            if r['ticker'] == ticker:
                result = r
                break
        
        if not result:
            return
        
        self.ticker_label.config(text=ticker)
        self.price_label.config(text=f"${result['current_price']:.2f}")
        
        if result['change'] >= 0:
            color = 'green'
            symbol = '+'
        else:
            color = 'red'
            symbol = ''
        
        self.change_label.config(text=f"{symbol}${result['change']:.2f}", foreground=color)
        self.change_pct_label.config(text=f"{symbol}{result['change_pct']:.2f}%", foreground=color)
        
        # Update metrics
        info = result['info']
        
        open_price = info.get('open', 'N/A')
        self.quote_metrics['Open'].config(text=f"${open_price:.2f}" if isinstance(open_price, (int, float)) else "N/A")
        self.quote_metrics['High'].config(text=f"${result['intraday_high']:.2f}")
        self.quote_metrics['Low'].config(text=f"${result['intraday_low']:.2f}")
        self.quote_metrics['Volume'].config(text=self.format_volume(result['volume']))
        self.quote_metrics['Avg Volume'].config(text=self.format_volume(info.get('averageVolume', 0)))
        self.quote_metrics['52 Week High'].config(text=f"${result['high_52w']:.2f}")
        self.quote_metrics['52 Week Low'].config(text=f"${result['low_52w']:.2f}")
        self.quote_metrics['Market Cap'].config(text=self.format_market_cap(info.get('marketCap', 0)))
        
        pe = info.get('trailingPE', 'N/A')
        self.quote_metrics['P/E Ratio'].config(text=f"{pe:.2f}" if isinstance(pe, (int, float)) else "N/A")
        
        div = info.get('dividendYield', 0)
        self.quote_metrics['Dividend'].config(text=f"{div*100:.2f}%" if div else "N/A")
        
        # Fundamentals
        self.fundamentals_metrics['Sector'].config(text=info.get('sector', 'N/A'))
        self.fundamentals_metrics['Industry'].config(text=info.get('industry', 'N/A'))
        
        beta = info.get('beta', 'N/A')
        self.fundamentals_metrics['Beta'].config(text=f"{beta:.2f}" if isinstance(beta, (int, float)) else "N/A")
        
        eps = info.get('trailingEps', 'N/A')
        self.fundamentals_metrics['EPS'].config(text=f"{eps:.2f}" if isinstance(eps, (int, float)) else "N/A")
        
        pb = info.get('priceToBook', 'N/A')
        self.fundamentals_metrics['P/B Ratio'].config(text=f"{pb:.2f}" if isinstance(pb, (int, float)) else "N/A")
        
        roe = info.get('returnOnEquity', 'N/A')
        self.fundamentals_metrics['ROE'].config(text=f"{roe*100:.2f}%" if isinstance(roe, (int, float)) else "N/A")
        
        # Display earnings analysis using Yahoo Finance
        thread = threading.Thread(target=self.display_earnings_analysis, args=(ticker,))
        thread.daemon = True
        thread.start()
        
        # Fetch news
        thread = threading.Thread(target=self.fetch_and_display_news, args=(ticker,))
        thread.daemon = True
        thread.start()
    
    def display_earnings_analysis(self, ticker):
        """Display earnings analysis with Yahoo Finance data"""
        self.status_var.set(f"Loading earnings for {ticker}...")
        
        try:
            stock = yf.Ticker(ticker)
            
            # Get quarterly financials
            quarterly_info = stock.quarterly_financials
            quarterly_revenue = stock.quarterly_revenue
            
            earnings_summary = f"EARNINGS HISTORY - {ticker}\n"
            earnings_summary += "=" * 60 + "\n\n"
            
            if quarterly_info is not None and len(quarterly_info.columns) > 0:
                # Show last 8 quarters (2 years)
                quarters_to_show = min(8, len(quarterly_info.columns))
                
                for i in range(quarters_to_show):
                    date = quarterly_info.columns[i]
                    try:
                        # Get net income for that quarter
                        net_income = quarterly_info.iloc[quarterly_info.index.get_loc('Net Income'), i]
                        revenue = quarterly_revenue.iloc[i] if quarterly_revenue is not None else None
                        
                        earnings_summary += f"📅 Quarter: {date.strftime('%Y-%m-%d')}\n"
                        
                        if revenue is not None and revenue != 0:
                            earnings_summary += f"   Revenue: ${revenue/1e9:.2f}B\n"
                        
                        if net_income is not None and net_income != 0:
                            earnings_summary += f"   Net Income: ${net_income/1e9:.2f}B\n"
                        
                        earnings_summary += "\n"
                    except:
                        continue
            else:
                # Fallback: Get from info
                info = stock.info
                earnings_summary += f"Company: {info.get('longName', 'N/A')}\n"
                earnings_summary += f"EPS (TTM): ${info.get('trailingEps', 'N/A')}\n"
                earnings_summary += f"EPS (Forward): ${info.get('forwardEps', 'N/A')}\n"
                earnings_summary += f"Earnings Date: {info.get('earningsDate', 'N/A')}\n\n"
                earnings_summary += "Note: Detailed quarterly earnings data not available.\n"
                earnings_summary += "Visit investor relations page for full history."
            
            self.earnings_info_text.config(state=tk.NORMAL)
            self.earnings_info_text.delete(1.0, tk.END)
            self.earnings_info_text.insert(1.0, earnings_summary)
            self.earnings_info_text.config(state=tk.DISABLED)
            
        except Exception as e:
            earnings_summary = f"Error loading earnings data: {str(e)}\n\n"
            earnings_summary += "This may happen if:\n"
            earnings_summary += "• Stock data is not available\n"
            earnings_summary += "• Network connection issue\n"
            earnings_summary += "• Ticker symbol is invalid\n\n"
            earnings_summary += "Visit Yahoo Finance directly for earnings history."
            
            self.earnings_info_text.config(state=tk.NORMAL)
            self.earnings_info_text.delete(1.0, tk.END)
            self.earnings_info_text.insert(1.0, earnings_summary)
            self.earnings_info_text.config(state=tk.DISABLED)
        
        self.status_var.set(f"Earnings loaded for {ticker}")
    
    def fetch_and_display_news(self, ticker):
        """Fetch and display news from Finnhub"""
        self.status_var.set(f"Loading news for {ticker}...")
        news_articles = self.fetch_finnhub_news(ticker)
        
        news_text = f"Latest News for {ticker}:\n\n"
        
        if news_articles:
            for i, article in enumerate(news_articles[:10], 1):
                headline = article.get('headline', 'N/A')
                source = article.get('source', 'N/A')
                summary = article.get('summary', '')
                
                news_text += f"{i}. {headline}\n"
                news_text += f"   Source: {source}\n"
                if summary:
                    news_text += f"   {summary[:150]}...\n"
                news_text += "\n"
        else:
            news_text += "No news found for this stock."
        
        self.news_text.config(state=tk.NORMAL)
        self.news_text.delete(1.0, tk.END)
        self.news_text.insert(1.0, news_text)
        self.news_text.config(state=tk.DISABLED)
    
    def display_chart(self, ticker, timeframe):
        """Display chart"""
        result = None
        for r in self.results:
            if r['ticker'] == ticker:
                result = r
                break
        
        if not result:
            return
        
        # Get data
        if timeframe == "1d":
            hist = self.get_intraday_data(ticker)
            is_intraday = True
        else:
            period_map = {
                '5d': '1mo', '1mo': '3mo', '3mo': '6mo', '6mo': '1y',
                '1y': '2y', '2y': '3y', '3y': '4y', '5y': '5y'
            }
            period = period_map.get(timeframe, '1y')
            hist = yf.Ticker(ticker).history(period=period)
            is_intraday = False
        
        if hist is None or len(hist) == 0:
            return
        
        self.current_chart_data = hist
        
        # Clear canvas
        for widget in self.chart_canvas_frame.winfo_children():
            widget.destroy()
        
        # Create chart
        fig = Figure(figsize=(12, 6), dpi=90)
        ax1 = fig.add_subplot(2, 1, 1)
        ax2 = fig.add_subplot(2, 1, 2)
        
        x = np.arange(len(hist))
        chart_type = self.chart_type_var.get().lower()
        
        # Plot price
        if chart_type == "candlestick":
            self.plot_candlestick(ax1, x, hist)
        elif chart_type == "line":
            ax1.plot(x, hist['Close'].values, linewidth=2, color='#1f77b4')
        elif chart_type == "ohlc":
            self.plot_ohlc(ax1, x, hist)
        
        # Add MAs
        if not is_intraday:
            if self.ma_20_var.get() and len(hist) >= 20:
                ma_20 = hist['Close'].rolling(20).mean()
                ax1.plot(x, ma_20.values, label='MA20', linewidth=1.5, color='orange', alpha=0.7)
            if self.ma_50_var.get() and len(hist) >= 50:
                ma_50 = hist['Close'].rolling(50).mean()
                ax1.plot(x, ma_50.values, label='MA50', linewidth=1.5, color='green', alpha=0.7)
            if self.ma_200_var.get() and len(hist) >= 200:
                ma_200 = hist['Close'].rolling(200).mean()
                ax1.plot(x, ma_200.values, label='MA200', linewidth=1.5, color='red', alpha=0.7)
        
        ax1.set_title(f"{ticker} - {timeframe.upper()}", fontsize=12, fontweight='bold', loc='left')
        ax1.set_ylabel('Price ($)')
        ax1.legend(loc='upper right', fontsize=8)
        ax1.grid(True, alpha=0.3)
        
        # X-axis labels
        num_ticks = min(8, len(x))
        tick_pos = np.linspace(0, len(x)-1, num_ticks, dtype=int)
        
        if is_intraday:
            tick_labels = [hist.index[i].strftime('%H:%M') for i in tick_pos]
        else:
            tick_labels = [hist.index[i].strftime('%m/%d') for i in tick_pos]
        
        ax1.set_xticks(tick_pos)
        ax1.set_xticklabels(tick_labels, fontsize=8)
        
        # Volume
        close_vals = hist['Close'].values
        colors = ['green' if close_vals[i] >= close_vals[i-1] else 'red' 
                  for i in range(1, len(close_vals))]
        ax2.bar(x[1:], hist['Volume'].values[1:], color=colors, alpha=0.6, width=0.8)
        ax2.set_ylabel('Volume')
        ax2.grid(True, alpha=0.3, axis='y')
        ax2.set_xticks(tick_pos)
        ax2.set_xticklabels(tick_labels, fontsize=8)
        
        fig.tight_layout()
        
        canvas = FigureCanvasTkAgg(fig, master=self.chart_canvas_frame)
        canvas.draw()
        canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
    
    def plot_candlestick(self, ax, x, hist):
        """Plot candlestick"""
        for i in range(len(hist)):
            o = float(hist['Open'].iloc[i])
            c = float(hist['Close'].iloc[i])
            h = float(hist['High'].iloc[i])
            l = float(hist['Low'].iloc[i])
            
            color = 'green' if c >= o else 'red'
            ax.plot([x[i], x[i]], [l, h], color=color, linewidth=1)
            ax.bar(x[i], abs(c - o), width=0.05, bottom=min(o, c), color=color, alpha=0.8)
    
    def plot_ohlc(self, ax, x, hist):
        """Plot OHLC"""
        for i in range(len(hist)):
            o = float(hist['Open'].iloc[i])
            c = float(hist['Close'].iloc[i])
            h = float(hist['High'].iloc[i])
            l = float(hist['Low'].iloc[i])
            
            color = 'green' if c >= o else 'red'
            ax.plot([x[i], x[i]], [l, h], color=color, linewidth=1)
            ax.plot([x[i]-0.15, x[i]], [o, o], color=color, linewidth=2)
            ax.plot([x[i], x[i]+0.15], [c, c], color=color, linewidth=2)
    
    def load_technical_chart(self):
        """Load technical chart"""
        if not self.selected_ticker:
            messagebox.showwarning("Error", "Select a stock first")
            return
        
        thread = threading.Thread(target=self.fetch_and_display_technical_chart)
        thread.daemon = True
        thread.start()
    
    def fetch_and_display_technical_chart(self):
        """Fetch data and display technical chart"""
        period_map = {
            '1d': '5d', '5d': '1mo', '1mo': '3mo', '3mo': '6mo', '6mo': '1y',
            '1y': '2y', '2y': '3y', '3y': '4y', '5y': '5y'
        }
        
        period = period_map.get(self.current_timeframe, '1y')
        
        try:
            hist = yf.Ticker(self.selected_ticker).history(period=period)
            
            if len(hist) == 0:
                messagebox.showerror("Error", f"Could not fetch data for {self.selected_ticker}")
                return
            
            self.current_chart_data = hist
            self.display_technical_chart()
        except Exception as e:
            messagebox.showerror("Error", f"Error fetching data: {str(e)}")
    
    def display_technical_chart(self):
        """Display technical analysis"""
        if not self.selected_ticker or self.current_chart_data is None:
            return
        
        hist = self.current_chart_data
        ticker = self.selected_ticker
        
        for widget in self.technical_canvas_frame.winfo_children():
            widget.destroy()
        
        num_plots = 1
        if self.rsi_var.get():
            num_plots += 1
        if self.macd_var.get():
            num_plots += 1
        
        fig = Figure(figsize=(12, 3*num_plots), dpi=90)
        x = np.arange(len(hist))
        
        ax1 = fig.add_subplot(num_plots, 1, 1)
        ax1.plot(x, hist['Close'].values, linewidth=2, color='#1f77b4')
        
        if self.ma_20_var.get() and len(hist) >= 20:
            ax1.plot(x, hist['Close'].rolling(20).mean().values, label='MA20', alpha=0.7)
        if self.ma_50_var.get() and len(hist) >= 50:
            ax1.plot(x, hist['Close'].rolling(50).mean().values, label='MA50', alpha=0.7)
        
        ax1.set_title(f"{ticker} Technical Analysis", fontsize=12, fontweight='bold')
        ax1.set_ylabel('Price')
        ax1.legend()
        ax1.grid(True, alpha=0.3)
        
        plot_idx = 2
        
        if self.rsi_var.get():
            ax_rsi = fig.add_subplot(num_plots, 1, plot_idx)
            rsi = self.calculate_rsi(hist['Close'])
            ax_rsi.plot(x, rsi.values, color='purple', linewidth=2)
            ax_rsi.axhline(70, color='r', linestyle='--', alpha=0.5)
            ax_rsi.axhline(30, color='g', linestyle='--', alpha=0.5)
            ax_rsi.set_ylabel('RSI')
            ax_rsi.set_ylim(0, 100)
            ax_rsi.grid(True, alpha=0.3)
            plot_idx += 1
        
        if self.macd_var.get():
            ax_macd = fig.add_subplot(num_plots, 1, plot_idx)
            macd, signal, hist_macd = self.calculate_macd(hist['Close'])
            colors = ['green' if h >= 0 else 'red' for h in hist_macd.values]
            ax_macd.bar(x, hist_macd.values, color=colors, alpha=0.3)
            ax_macd.plot(x, macd.values, color='blue', linewidth=2)
            ax_macd.plot(x, signal.values, color='red', linewidth=2)
            ax_macd.set_ylabel('MACD')
            ax_macd.grid(True, alpha=0.3)
        
        fig.tight_layout()
        canvas = FigureCanvasTkAgg(fig, master=self.technical_canvas_frame)
        canvas.draw()
        canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        
        self.status_var.set(f"Technical chart loaded for {ticker}")
    
    def calculate_rsi(self, data, period=14):
        """Calculate RSI"""
        delta = data.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
        rs = gain / loss
        return 100 - (100 / (1 + rs))
    
    def calculate_macd(self, data):
        """Calculate MACD"""
        ema12 = data.ewm(span=12).mean()
        ema26 = data.ewm(span=26).mean()
        macd = ema12 - ema26
        signal = macd.ewm(span=9).mean()
        histogram = macd - signal
        return macd, signal, histogram
    
    def format_volume(self, vol):
        """Format volume"""
        if vol >= 1_000_000:
            return f"{vol/1_000_000:.2f}M"
        elif vol >= 1_000:
            return f"{vol/1_000:.2f}K"
        return f"{vol:.0f}"
    
    def format_market_cap(self, cap):
        """Format market cap"""
        if cap >= 1_000_000_000:
            return f"${cap/1_000_000_000:.2f}B"
        elif cap >= 1_000_000:
            return f"${cap/1_000_000:.2f}M"
        return f"${cap:.0f}"

def main():
    root = tk.Tk()
    app = StockAnalyzerGUI(root)
    root.mainloop()

if __name__ == "__main__":
    main()

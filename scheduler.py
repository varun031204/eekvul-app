from utils.data_fetch     import fetch_ohlcv
from utils.indicators     import compute_sma, compute_bbands
from utils.alerts         import check_bband_breakouts


from apscheduler.schedulers.blocking import BlockingScheduler
from datetime import datetime
from utils.data_fetch import fetch_ohlcv

def daily_job():
    # 1) Fetch the data
    df = fetch_ohlcv('^NSEI', start='2015-01-01', interval='1d')

    # 2) Compute your indicators
    df['SMA20']       = compute_sma(df['Close'], window=20)
    df['UpperBB'], df['LowerBB'] = compute_bbands(df['Close'], window=20, n_std=2)

    # 3) Check for alerts
    messages = check_bband_breakouts(df)
    if messages:
        for msg in messages:
            print(f"⚠️ ALERT for ^NSEI: {msg}")
            # TODO: replace this print() with your email/webhook call
    else:
        print("No alerts today.")


if __name__ == '__main__':
    from apscheduler.schedulers.blocking import BlockingScheduler
    sched = BlockingScheduler()
    sched.add_job(daily_job, 'interval', hours=24)
    print("Scheduler started, running daily_job every 24h.")
    sched.start()

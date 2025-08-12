def compute_sma(series, window=6):
    return series.rolling(window).mean()

def compute_bbands(series, window=6, n_std=2):
    sma = series.rolling(window).mean()
    std = series.rolling(window).std()
    return sma + n_std * std, sma - n_std * std


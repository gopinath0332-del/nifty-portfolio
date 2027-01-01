> The first request for this project, kept as history. The strategy it describes was removed on 2027-01-01; the live rules are in [MONTHLY_MOMENTUM_RULES.md](MONTHLY_MOMENTUM_RULES.md).

i want to trade in Nifty 500 stocks on daily timeframe. Conditions for entry is the stock-donchain.pine file. I am using zerodha broker for trading. Default settings for the the indicatore in pine available in the screenshot.

quantity of stock to buy is worth of 20000. idea is to create a portfolio of amount 2,00,000. Maximum stocks to be in portfolio is 10.

All the entry, exit, buy signal, exit signal should be notified to my discord server webhook url - https://discord.com/api/webhooks/<id>/<token>

All the secert keys and other infromation should be stored in the .env file and i need a flag to disable the order placement in the exchange.

I will be deploying this application in the raspberry pi 5 prodcution server.
Analyse the pine script file and convert it to the application python script.

authentication for zerodha is already handled in the this application D:\Workspace\nifty-strike-engine

from flask import Flask, render_template, jsonify
import pandas as pd
from datetime import datetime

app = Flask(__name__)

def load_data():
    df = pd.read_excel('DUMMY DATA.xlsx', sheet_name='DATA')
    df = df.dropna(subset=['CANDIDATE NAME'])
    return df

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/data')
def get_data():
    df = load_data()
    total    = len(df)
    accepted = int((df["OFFER ACCEPTED"] == "Yes").sum())
    visa_ok  = int((df["VISA STATUS"] == "Received").sum())
    med_fit  = int((df["MEDICAL STATUS"] == "Fit").sum())
    joined   = int((df["JOINED"] == "Yes").sum())
    ready    = int(df["FLIGHT STATUS"].isin(["Ready to Fly","Ticket Booked"]).sum())
    rejected = int((df["VISA STATUS"] == "Rejected").sum())
    unfit    = int((df["MEDICAL STATUS"] == "Unfit").sum())
    conv     = round(joined / max(accepted, 1) * 100, 1)

    # Client breakdown
    clients = []
    for client in sorted(df["COMPANY (CLIENT)"].dropna().unique()):
        cdf = df[df["COMPANY (CLIENT)"] == client]
        clients.append({
            "name":     client,
            "total":    len(cdf),
            "accepted": int((cdf["OFFER ACCEPTED"] == "Yes").sum()),
            "visa_ok":  int((cdf["VISA STATUS"] == "Received").sum()),
            "fit":      int((cdf["MEDICAL STATUS"] == "Fit").sum()),
            "joined":   int((cdf["JOINED"] == "Yes").sum()),
            "salary":   f"${cdf['BASIC SALARY'].mean():.0f}"
        })

    # Action required
    action = []
    mask = (
        df["VISA STATUS"].isin(["Rejected","Error","Awaited"]) |
        (df["MEDICAL STATUS"] == "Unfit") |
        (df["OFFER ACCEPTED"] == "No")
    )
    for _, row in df[mask].iterrows():
        if row["VISA STATUS"] == "Rejected":   issue = "Visa Rejected"
        elif row["VISA STATUS"] == "Error":    issue = "Visa Error"
        elif row["VISA STATUS"] == "Awaited":  issue = "Visa Awaited"
        elif row["MEDICAL STATUS"] == "Unfit": issue = "Medical Unfit"
        else:                                  issue = "Offer Not Accepted"
        action.append({
            "name":     row["CANDIDATE NAME"],
            "client":   row["COMPANY (CLIENT)"],
            "position": row["POSITION APPLIED"],
            "issue":    issue
        })

    # Flight ready
    flight = []
    fdf = df[df["FLIGHT STATUS"].isin(["Ready to Fly","Ticket Booked"])]
    for _, row in fdf.iterrows():
        try:    fd = pd.to_datetime(row["FLIGHT DATE"]).strftime("%d-%b-%Y")
        except: fd = "-"
        flight.append({
            "name":     row["CANDIDATE NAME"],
            "client":   row["COMPANY (CLIENT)"],
            "position": row["POSITION APPLIED"],
            "status":   row["FLIGHT STATUS"],
            "date":     fd
        })

    # Narrative
    narrative = (
        f"As of {datetime.today().strftime('%d %B %Y')}, the recruitment pipeline contains "
        f"{total} candidates across {df['COMPANY (CLIENT)'].nunique()} client companies. "
        f"{accepted} candidates ({round(accepted/total*100)}%) have accepted offers. "
        f"Visa: {visa_ok} received, {rejected} rejected. "
        f"Medical: {med_fit} fit, {unfit} unfit. "
        f"{ready} candidates are flight-ready and {joined} have joined. "
        f"Conversion rate: {conv}%."
    )

    return jsonify({
        "kpis": {
            "total": total, "accepted": accepted,
            "visa_ok": visa_ok, "med_fit": med_fit,
            "joined": joined, "ready": ready,
            "rejected": rejected, "conv": f"{conv}%"
        },
        "clients":   clients,
        "action":    action,
        "flight":    flight,
        "narrative": narrative,
        "date":      datetime.today().strftime('%d %B %Y')
    })

if __name__ == '__main__':
    app.run(debug=True)
from flask import Flask, request

from blynk_api import update_blynk
from fuzzy import fuzzy_logic

from statistics import (
    get_today_count,
    get_tenang_percentage
)

from database import (
    create_database,
    save_data
)

app = Flask(__name__)

create_database()


@app.route('/sensor', methods=['POST'])
def sensor():

    data = request.json

    if not data:

        return {
            "error": "No JSON received"
        }, 400

    amplitude = data.get(
        "amplitude",
        0
    )

    motion = data.get(
        "motion",
        0
    )

    status, fuzzy_score = fuzzy_logic(
        amplitude,
        motion
    )

    save_data(
        amplitude,
        motion,
        status
    )

    today_count = get_today_count()

    tenang_percentage = (
        get_tenang_percentage()
    )

    print("\n============================")
    print("Amplitude :", amplitude)
    print("Motion    :", motion)
    print("Status    :", status)
    print("Fuzzy     :", fuzzy_score)
    print("Today     :", today_count)
    print("Tenang %  :", tenang_percentage)
    print("============================")

    update_blynk(
        amplitude,
        motion,
        fuzzy_score,
        status,
        today_count,
        tenang_percentage
    )

    return {
        "status": status,
        "fuzzy": fuzzy_score
    }


if __name__ == '__main__':

    app.run(
        host='0.0.0.0',
        port=5000,
        debug=True
    )
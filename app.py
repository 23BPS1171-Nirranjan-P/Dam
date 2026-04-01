from flask import Flask, request, jsonify, render_template
from agent import ReservoirAgent
from negotiation import negotiate

app = Flask(__name__)
@app.route('/')
def home():
    return render_template('index.html')
@app.route('/simulate', methods=['POST'])
def simulate():
    data = request.json

    rainfall = data.get("rainfall", 0)
    storage = data.get("storage", 0)
    states = data.get("states", {})

    total_water = rainfall + storage

    agents = [
        ReservoirAgent(
            name,
            info["demand"],
            info["priority"],
            info["min_requirement"]
        )
        for name, info in states.items()
    ]

    allocation, explanation = negotiate(agents, total_water, rounds=15)

    return jsonify({
        "total_water": total_water,
        "allocation": allocation,
        "explanation": explanation
    })

if __name__ == '__main__':
    app.run(debug=True)
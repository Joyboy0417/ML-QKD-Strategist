import pandas as pd
import joblib
import os
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, confusion_matrix, classification_report
import sys
from typing import Dict, Any, List

# --- 1. Import All Our Forged Pillars ---
try:
    from logging_config import setup_logging
    import qkd_core
    import classical_channel
except ImportError as e:
    print(f"❌ ERROR: Missing a core module. {e}")
    print("Ensure all scripts (qkd_core.py, etc.) and logging_config.py are present.")
    sys.exit(1)

log = setup_logging()

# --- 2. The "War Game" (Dataset Generation) ---

def run_war_game(num_qubits: int, is_eavesdropping: bool) -> Dict[str, Any]:
    """
    Runs one "war game" scenario.
    
    It runs BOTH BB84 and E91 in the *exact same* scenario
    and returns the truth of *both* outcomes.
    
    Args:
        num_qubits: The number of qubits/entangled pairs to use.
        is_eavesdropping: If True, Eve will intercept the channel.
    
    Returns:
        A dictionary containing BB84 and E91 metrics for comparison.
    """
    
    # --- Run BB84 ---
    bb84_data = qkd_core.run_qkd_session(num_qubits, is_eavesdropping)
    bb84_sifted_alice, bb84_sifted_bob = classical_channel.sift_keys(
        bb84_data["alice_bases"], bb84_data["bob_bases"],
        bb84_data["alice_bits"], bb84_data["bob_bits"]
    )
    bb84_qber = classical_channel.calculate_qber(bb84_sifted_alice, bb84_sifted_bob)
    bb84_sift_rate = len(bb84_sifted_alice) / num_qubits
    
    # --- Run E91 ---
    e91_data = qkd_core.run_e91_session(num_qubits, is_eavesdropping)
    e91_results = classical_channel.process_e91_results(
        e91_data["alice_bases"], e91_data["alice_bits"],
        e91_data["bob_bases"], e91_data["bob_bits"]
    )
    e91_qber = e91_results["qber"]
    e91_sift_rate = len(e91_results["sifted_alice_key"]) / num_qubits
    e91_bell_S = e91_results["bell_parameter_S"]
    
    return {
        "bb84_qber": bb84_qber,
        "bb84_sift_rate": bb84_sift_rate,
        "e91_qber": e91_qber,
        "e91_sift_rate": e91_sift_rate,
        "e91_bell_S": e91_bell_S
    }

def generate_strategist_dataset(num_samples: int = 100, num_qubits: int = 64) -> pd.DataFrame:
    """
    Generates the "book of war" for our Strategist.
    
    We must define the "Ground Truth" for our model to learn.
    
    Args:
        num_samples: Number of samples to generate for each scenario type.
        num_qubits: Number of qubits/entangled pairs per simulation.
    
    Returns:
        A pandas DataFrame containing the training dataset.
    """
    log.info(f"Generating 'Book of War' dataset with {num_samples*2} samples...")
    data = []
    
    # --- "Peace" Scenarios (Secure, No Eve) ---
    for _ in range(num_samples):
        game_results = run_war_game(num_qubits, is_eavesdropping=False)
        
        # This is our "Ground Truth" -- the "Oracle" we create
        # In peacetime, both protocols are "True" (S > 2).
        # We must command the Strategist to choose the *best* one.
        # BB84 is simpler and has a higher sift rate.
        command = "USE_BB84" # This is our "label"
        
        game_results["command"] = command
        data.append(game_results)
    
    # --- "War" Scenarios (Eavesdropping Attack) ---
    for _ in range(num_samples):
        game_results = run_war_game(num_qubits, is_eavesdropping=True)
        # This is our "Ground Truth"
        # In wartime, BB84 is a lie (QBER > 20%).
        # E91 is the only one that *proves* the lie (Bell S <= 2).
        # The true command is to trust E91's judgment.
        command = "USE_E91" # This is our "label"
        
        game_results["command"] = command
        data.append(game_results)
        
    log.info("'Book of War' generation complete.")
    return pd.DataFrame(data)

# --- 3. The "Strategist" (Model Training) ---

def train_strategist(df: pd.DataFrame) -> None:
    """
    Trains the Random Forest model on the "book of war".
    
    Args:
        df: The pandas DataFrame containing the training dataset.
    """
    log.info("--- Training the ML Strategist ---")
    
    # The "Evidence" (X) is what our *probe* will see.
    # A probe only runs BB84, as it's the fastest.
    features = ["bb84_qber", "bb84_sift_rate"]
    
    # The "Command" (y) is the Strategist's final judgment.
    target = "command"
    
    X = df[features]
    y = df[target]
    
    # We must convert our commands ("USE_BB84") into numbers
    y = y.astype('category').cat.codes
    
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    log.info(f"Data split: {len(X_train)} training samples, {len(X_test)} testing samples.")
    
    model = RandomForestClassifier(n_estimators=100, max_depth=8, random_state=42)
    log.info("Training the Random Forest Strategist...")
    model.fit(X_train, y_train)
    log.info("Training completed!")
    
    y_pred = model.predict(X_test)
    accuracy = accuracy_score(y_test, y_pred)
    
    log.info(f"Strategist Accuracy: {accuracy*100:.2f}%")
    log.info(f"Confusion Matrix:\n{confusion_matrix(y_test, y_pred)}")
    
    # --- Save the Forged "Brain" ---
    model_directory = "ml_model"
    os.makedirs(model_directory, exist_ok=True)
    model_path = os.path.join(model_directory, "qkd_strategist.pkl")
    joblib.dump(model, model_path)
    log.info(f"Strategist brain saved to '{model_path}'")

# --- 4. Main Execution ---

if __name__ == "__main__":
    # When this script is run, it performs all steps:
    # 1. Generate the "book of war"
    # 2. Train the Strategist on that data
    dataset = generate_strategist_dataset(num_samples=250, num_qubits=64)
    train_strategist(dataset)

# ML-Powered QKD Strategist

This project implements an intelligent, adaptive Quantum Key Distribution (QKD) system. It uses a machine learning "Strategist" to analyze the quantum channel in real-time and dynamically select the optimal protocol (BB84 or E91) to ensure a secure key exchange.

---

## 🧠 The "Strategist" Concept

The core of this project is a **two-phase intelligent session**:

1.  **[Phase 1: Probe]** The system first runs a small, fast **BB84 "probe"** (e.g., 64 qubits) to "listen" to the channel and gather initial statistics (QBER, Sift Rate).
2.  **[Phase 2: Consult]** These statistics are fed to a pre-trained **Random Forest "Strategist"** (the ML model, `qkd_strategist.pkl`).
3.  **[Phase 3: Execute]** The Strategist makes a command based on its training:
    * **If "Peace" (low QBER):** It commands **`USE_BB84`**. The system then runs a full, fast BB84 session to forge the key.
    * **If "War" (high QBER):** It commands **`USE_E91`**. The system runs the E91 protocol, which uses the **Bell Test ($S$)** to mathematically *prove* the eavesdropper's presence and aborts the mission.

This adaptive approach combines the speed of BB84 in secure channels with the provable security of E91 in attacked channels.

---

## 🛠️ How It Works: The Five Pillars

The project is built on five core Python modules:

* **`qkd_core.py` (The Armory):**
    * Simulates the quantum physics for *both* protocols.
    * `run_qkd_session()`: A full, iterative **BB84** (prepare-and-measure) simulation.
    * `run_e91_session()`: A full, iterative **E91** (entanglement-based) simulation.

* **`classical_channel.py` (The Processor):**
    * Processes the raw results from the quantum channel.
    * `sift_keys()`: Performs classical sifting for BB84.
    * `process_e91_results()`: A complex processor for E91 that calculates both the QBER (for the key) and the **Bell Parameter ($S$)** (for the truth-test).

* **`train_model.py` (The Brain Forge):**
    * This script forges the "Strategist" brain (`qkd_strategist.pkl`).
    * It runs hundreds of "war games," simulating *both* protocols in "Peace" and "War" to build a "book of truth."
    * It then trains the `RandomForestClassifier` on this book to create the final, 100%-accurate model.

* **`main.py` (The Spine):**
    * The master script that brings the Strategist to life.
    * It loads the "brain," runs the **Probe -> Consult -> Execute** cycle, and makes the final decision to forge a key or abort.

* **`auth_layer.py` (The Shield):**
    * The final security step. If a secure key is forged, this module uses the `cryptography` library to generate an **HMAC signature** for a message, proving the key's power.

---

## 🚀 How to Run

1.  **Install Tools:**
    ```bash
    pip install -r requirements.txt
    ```

2.  **Forge the "Brain":**
    (You only need to do this once.)
    ```bash
    python train_model.py
    ```

3.  **Run the Final Project:**

    * **Test 1: Secure Channel ("Peace")**
        The Strategist will choose BB84.
        ```bash
        python main.py
        ```

    * **Test 2: Eavesdropper ("War")**
        The Strategist will detect the attack and command E91, which will fail the Bell test and abort.
        ```bash
        python main.py --attack
        ```

---

## ⚙️ Technologies Used

* **Quantum Simulation:** `qiskit` & `qiskit-aer`
* **ML Strategist:** `scikit-learn` (RandomForestClassifier)
* **Data Handling:** `pandas` & `numpy`
* **Model Saving:** `joblib`
* **Authentication:** `cryptography`
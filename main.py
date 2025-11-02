import argparse
import os
import sys
import pandas as pd
import joblib
from sklearn.ensemble import RandomForestClassifier

# --- 1. Import All Four Pillars ---
try:
    from logging_config import setup_logging
    import qkd_core
    import classical_channel
    import auth_layer
except ImportError as e:
    print(f"❌ ERROR: Missing a core module. {e}")
    sys.exit(1)

# --- Setup the Scribe ---
log = setup_logging()

# --- 2. Load The Forged "Strategist" Brain ---

def load_strategist(model_path: str) -> RandomForestClassifier:
    """
    Loads the pre-trained QKD Strategist model.
    
    Args:
        model_path: Path to the saved model file.
    
    Returns:
        The loaded RandomForestClassifier model.
    """
    try:
        model = joblib.load(model_path)
        log.info(f"ML Strategist '{model_path}' loaded successfully.")
        
        # The model was trained on these features
        model.feature_names_ = ["bb84_qber", "bb84_sift_rate"]
        
        # The model was trained on these commands (0 = USE_BB84, 1 = USE_E91)
        model.command_names_ = ["USE_BB84", "USE_E91"]
        
        return model
    except FileNotFoundError:
        log.critical(f"❌ CRITICAL ERROR: Model file '{model_path}' not found.")
        log.critical("Please run 'python train_model.py' first to forge the Strategist.")
        sys.exit(1)

# --- 3. The Main Execution Function ---

def run_intelligent_qkd_session(
    probe_qubits: int, 
    full_qubits: int, 
    is_eavesdropping: bool, 
    strategist: RandomForestClassifier
) -> None:
    """
    Executes the full, two-phase intelligent QKD session.
    
    Args:
        probe_qubits: Number of qubits for the initial probe phase.
        full_qubits: Number of qubits/entangled pairs for the full protocol.
        is_eavesdropping: If True, simulate an eavesdropping attack.
        strategist: The trained ML model that decides the protocol.
    """
    log.info("="*50)
    log.info("   ML-POWERED QKD STRATEGIST - START SESSION   ")
    log.info("="*50)
    
    try:
        # --- [PHASE 1: PROBE PHASE (BB84)] ---
        log.info(f"--- [PHASE 1: PROBE] ---")
        log.info(f"Running FAST BB84 probe ({probe_qubits} qubits)...")
        if is_eavesdropping:
            log.warning("🔔 ALERT: Simulating an Eavesdropper on the channel.")
        else:
            log.info("Simulating a SECURE channel.")
            
        probe_data = qkd_core.run_qkd_session(probe_qubits, is_eavesdropping)
        probe_s_alice, probe_s_bob = classical_channel.sift_keys(
            probe_data["alice_bases"], probe_data["bob_bases"],
            probe_data["alice_bits"], probe_data["bob_bits"]
        )
        probe_qber = classical_channel.calculate_qber(probe_s_alice, probe_s_bob)
        probe_sift_rate = len(probe_s_alice) / probe_qubits
        
        log.info(f"Probe Results: QBER={probe_qber*100:.2f}%, SiftRate={probe_sift_rate*100:.2f}%")
        
        # --- [PHASE 2: CONSULT STRATEGIST] ---
        log.info(f"\n--- [PHASE 2: CONSULT] ---")
        log.info("Feeding probe results to the ML Strategist...")
        
        probe_evidence = pd.DataFrame(
            [[probe_qber, probe_sift_rate]], 
            columns=strategist.feature_names_
        )
        
        command_code = strategist.predict(probe_evidence)[0]
        command = strategist.command_names_[command_code]
        log.info(f"STRATEGIST COMMAND: *** {command} ***")
        
        # --- [PHASE 3: COMMAND PHASE (Execute Full Protocol)] ---
        log.info(f"\n--- [PHASE 3: EXECUTE] ---")
        final_key = None # This will hold our final, true key
        
        if command == "USE_BB84":
            log.info(f"Executing FULL BB84 session ({full_qubits} qubits)...")
            bb84_data = qkd_core.run_qkd_session(full_qubits, is_eavesdropping)
            s_alice, s_bob = classical_channel.sift_keys(
                bb84_data["alice_bases"], bb84_data["bob_bases"],
                bb84_data["alice_bits"], bb84_data["bob_bits"]
            )
            qber = classical_channel.calculate_qber(s_alice, s_bob)
            
            # Final check: Is the *full* run also secure?
            if qber > 0.11: # 11% is the theoretical security limit
                log.critical(f"❌ ABORT: Full BB84 run failed! QBER is {qber*100:.2f}%.")
            else:
                log.info(f"Full BB84 run successful (QBER: {qber*100:.2f}%).")
                final_key = s_alice # Use Alice's key
                
        elif command == "USE_E91":
            log.info(f"Executing FULL E91 session ({full_qubits} pairs)...")
            e91_data = qkd_core.run_e91_session(full_qubits, is_eavesdropping)
            e91_results = classical_channel.process_e91_results(
                e91_data["alice_bases"], e91_data["alice_bits"],
                e91_data["bob_bases"], e91_data["bob_bits"]
            )
            
            bell_S = e91_results["bell_parameter_S"]
            qber = e91_results["qber"]
            
            # Final check: Did the Bell test prove the truth?
            if bell_S <= 2.0:
                log.critical(f"❌ ABORT: E91 Bell test FAILED! S = {bell_S:.4f}. Eve detected.")
            elif qber > 0.11:
                log.critical(f"❌ ABORT: E91 QBER too high! QBER is {qber*100:.2f}%.")
            else:
                log.info(f"Full E91 run successful (Bell S: {bell_S:.4f}, QBER: {qber*100:.2f}%).")
                final_key = e91_results["sifted_alice_key"]
        
        # --- [PHASE 4: AUTHENTICATION] ---
        if final_key:
            log.info(f"\n--- [PHASE 4: AUTHENTICATE] ---")
            secure_key_hex = classical_channel.privacy_amplification(final_key)
            log.info(f"Final Amplified Key: {secure_key_hex[:12]}...")
            message_to_sign = "Project_Strategist_Data_Packet_001"
            signature = auth_layer.generate_hmac(secure_key_hex, message_to_sign)
            
            if signature:
                log.info("Message signed successfully.")
                log.info(f"    Message: {message_to_sign}")
                log.info(f"    HMAC Signature: {signature}")
            else:
                log.error("❌ FAILED to generate final HMAC signature.")
        else:
            log.warning("\n--- [SESSION ENDED: NO KEY FORGED] ---")
            
    except Exception as e:
        log.critical(f"--- 💥 UNHANDLED PROJECT FAILURE 💥 ---")
        log.critical(f"An error occurred: {e}", exc_info=True)
    finally:
        log.info("="*50)
        log.info("   ML-POWERED QKD STRATEGIST - END SESSION   ")
        log.info("="*50)

# --- 4. The Entry Point ---

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run the ML-Powered QKD Strategist.")
    parser.add_argument(
        '--attack',
        action='store_true',
        help="Simulate an eavesdropping attack (Eve) on the channel."
    )
    parser.add_argument(
        '-p', '--probe',
        type=int,
        default=64,
        help="Number of qubits for the initial PROBE phase."
    )
    parser.add_argument(
        '-f', '--full',
        type=int,
        default=256,
        help="Number of qubits for the FULL key exchange phase."
    )
    
    args = parser.parse_args()
    
    # Load the brain
    model_path = os.path.join("ml_model", "qkd_strategist.pkl")
    strategist_model = load_strategist(model_path)
    
    # Give the command
    run_intelligent_qkd_session(
        probe_qubits=args.probe, 
        full_qubits=args.full,
        is_eavesdropping=args.attack, 
        strategist=strategist_model
    )
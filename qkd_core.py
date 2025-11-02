import numpy as np
from qiskit import QuantumCircuit, transpile
from qiskit_aer import AerSimulator
from typing import List, Tuple, Dict, Any
import logging
import math

# Get the logger we configured
log = logging.getLogger(__name__)

# A constant, unchanging truth
SIMULATOR = AerSimulator()

def create_alice_qubits(num_qubits: int) -> Tuple[List[int], List[str], QuantumCircuit]:
    """
    Alice generates her random bits and bases and prepares the quantum circuit.
    
    Args:
        num_qubits: The number of qubits for the exchange.

    Returns:
        A tuple of (bits, bases, quantum_circuit).
    """
    log.debug(f"Alice preparing {num_qubits} qubits...")
    bits = np.random.randint(2, size=num_qubits).tolist()
    bases = np.random.choice(['X', 'Z'], size=num_qubits).tolist()
    
    qc = QuantumCircuit(num_qubits, num_qubits)
    
    for i in range(num_qubits):
        # --- Apply Bit Value FIRST (The Truth) ---
        if bits[i] == 1:
            qc.x(i)  # Encodes |1>
        
        # --- Apply Basis SECOND ---
        if bases[i] == 'X':
            qc.h(i)  # Encodes |+> or |->
            
    return bits, bases, qc

def simulate_eavesdropping(qc: QuantumCircuit, num_qubits: int) -> QuantumCircuit:
    """
    Eve performs an Intercept-Resend attack, corrupting the state.
    
    Args:
        qc: The quantum circuit from Alice.
        num_qubits: The number of qubits.

    Returns:
        The modified, corrupted quantum circuit.
    """
    log.warning("EVE: Intercepting and measuring all qubits...")
    eve_bases = np.random.choice(['X', 'Z'], size=num_qubits).tolist()
    
    for i in range(num_qubits):
        if eve_bases[i] == 'X':
            qc.h(i)
        
        qc.measure(i, i)  # Eve's measurement
        qc.barrier(i)     # A mark of her interference
        
        # Eve must "resend," but her measurement has already
        # collapsed the state, introducing the error.
    
    return qc

def measure_bob_qubits(qc: QuantumCircuit, num_qubits: int) -> Tuple[List[int], List[str]]:
    """
    Bob generates his random bases and measures the incoming qubits.
    
    Args:
        qc: The (potentially corrupted) quantum circuit.
        num_qubits: The number of qubits.

    Returns:
        A tuple of (measured_bits, bob_bases).
    """
    log.debug(f"Bob preparing to measure {num_qubits} qubits...")
    bases = np.random.choice(['X', 'Z'], size=num_qubits).tolist()
    
    for i in range(num_qubits):
        if bases[i] == 'X':
            qc.h(i)
        qc.measure(i, i)
        
    result = SIMULATOR.run(qc, shots=1).result()
    counts = list(result.get_counts().keys())[0]
    
    # Qiskit's bit order is LSB, so we must reverse it
    measured_bits = [int(bit) for bit in reversed(counts)]
    
    return measured_bits, bases

def run_qkd_session(num_qubits: int, is_eavesdropping: bool) -> Dict[str, Any]:
    """
    Main function to run a full QKD simulation.
    
    Args:
        num_qubits: The number of qubits for the session.
        is_eavesdropping: If True, Eve will intercept the channel.

    Returns:
        A dictionary of all raw data from the session.
    """
    log.debug("New QKD session starting.")
    alice_bits, alice_bases, qc = create_alice_qubits(num_qubits)
    
    if is_eavesdropping:
        qc = simulate_eavesdropping(qc, num_qubits)
        
    bob_bits, bob_bases = measure_bob_qubits(qc, num_qubits)
    
    return {
        "alice_bits": alice_bits,
        "alice_bases": alice_bases,
        "bob_bits": bob_bits,
        "bob_bases": bob_bases,
    }

def _create_single_bell_pair() -> QuantumCircuit:
    """
    Creates a single entangled Bell pair in the |\Psi^-> state.
    
    This is a 2-qubit circuit.
    
    Returns:
        A 2-qubit quantum circuit with an entangled Bell pair.
    """
    qc = QuantumCircuit(2, 2)
    # Alice's qubit is 0, Bob's qubit is 1
    qc.h(0)
    qc.x(1)
    qc.cx(0, 1)
    qc.z(0)
    qc.barrier()
    return qc

def _simulate_e91_eve_on_single_pair(qc: QuantumCircuit) -> QuantumCircuit:
    """
    Eve intercepts Bob's *single* qubit (qubit 1), measures it,
    and destroys the entanglement.
    
    Args:
        qc: The quantum circuit with a single Bell pair.
    
    Returns:
        The modified, corrupted quantum circuit.
    """
    # Eve measures Bob's qubit (qubit 1) in a random 'Z' or 'X' basis
    if np.random.rand() > 0.5:
        qc.h(1)
    qc.measure(1, 1) # Eve's measurement
    qc.barrier()
    return qc

def run_e91_session(num_qubits: int, is_eavesdropping: bool) -> Dict[str, Any]:
    """
    Main function to run a full E91 (Ekert) QKD simulation.
    
    This is now an ITERATIVE simulation, running 'num_qubits'
    of small, 2-qubit circuits to prevent memory overflow.
    
    Args:
        num_qubits: The number of entangled pairs for the session.
        is_eavesdropping: If True, Eve will intercept and break entanglement.

    Returns:
        A dictionary of all raw data from the session.
    """
    log.debug(f"New E91 session starting (Iterative, {num_qubits} pairs)...")
    
    # 1. Define the true Bell Test (CHSH) bases
    alice_basis_labels = ['a1', 'a2', 'a3']
    bob_basis_labels = ['b1', 'b2', 'b3']
    
    alice_angles = {'a1': 0, 'a2': math.pi/4, 'a3': math.pi/2}
    bob_angles = {'b1': math.pi/4, 'b2': math.pi/2, 'b3': 3*math.pi/4}
    
    # 2. Choose ALL bases first (this is the true protocol)
    all_alice_bases = np.random.choice(alice_basis_labels, size=num_qubits).tolist()
    all_bob_bases = np.random.choice(bob_basis_labels, size=num_qubits).tolist()
    
    final_alice_bits = []
    final_bob_bits = []
    
    # 3. --- This is the new truth: Loop for each qubit ---
    for i in range(num_qubits):
        # A. Create ONE Bell pair (a 2-qubit circuit)
        qc = _create_single_bell_pair()
        
        # B. Eve intercepts (if present)
        if is_eavesdropping:
            qc = _simulate_e91_eve_on_single_pair(qc)
        
        # C. Apply measurement bases for *this pair*
        alice_base = all_alice_bases[i]
        bob_base = all_bob_bases[i]
        
        qc.ry(alice_angles[alice_base], 0) # Apply to Alice's qubit (0)
        qc.ry(bob_angles[bob_base], 1)   # Apply to Bob's qubit (1)
        
        # D. Measure this single pair
        qc.measure([0, 1], [0, 1])
        
        # E. Run the tiny 2-qubit simulation
        result = SIMULATOR.run(qc, shots=1).result()
        counts = list(result.get_counts().keys())[0]
        
        # Bits are reversed: '10' -> alice=0, bob=1
        all_bits = [int(bit) for bit in reversed(counts)]
        
        final_alice_bits.append(all_bits[0])
        final_bob_bits.append(all_bits[1])
    
    log.debug("E91 iterative simulation complete.")
    return {
        "alice_bits": final_alice_bits,
        "alice_bases": all_alice_bases,
        "bob_bits": final_bob_bits,
        "bob_bases": all_bob_bases,
    }

if __name__ == '__main__':
    # A test to prove the module's truth
    logging.basicConfig(level=logging.INFO)
    log.info("--- Testing QKD Core Module (BB84) ---")
    
    secure_results = run_qkd_session(num_qubits=20, is_eavesdropping=False)
    log.info(f"Secure Alice Bases: {secure_results['alice_bases']}")
    log.info(f"Secure Bob Bases:   {secure_results['bob_bases']}")
    
    attacked_results = run_qkd_session(num_qubits=20, is_eavesdropping=True)
    log.info(f"Attacked Alice Bases: {attacked_results['alice_bases']}")
    log.info(f"Attacked Bob Bases:   {attacked_results['bob_bases']}")
    
    log.info("--- Testing QKD Core Module (E91) ---")
    
    secure_e91_results = run_e91_session(num_qubits=20, is_eavesdropping=False)
    log.info(f"Secure E91 Alice Bases: {secure_e91_results['alice_bases']}")
    log.info(f"Secure E91 Bob Bases:   {secure_e91_results['bob_bases']}")
    
    attacked_e91_results = run_e91_session(num_qubits=20, is_eavesdropping=True)
    log.info(f"Attacked E91 Alice Bases: {attacked_e91_results['alice_bases']}")
    log.info(f"Attacked E91 Bob Bases:   {attacked_e91_results['bob_bases']}")
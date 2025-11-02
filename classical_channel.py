import numpy as np
import hashlib
from typing import List, Tuple, Dict, Any
import logging
import math

log = logging.getLogger(__name__)

def sift_keys(
    alice_bases: List[str], 
    bob_bases: List[str], 
    alice_bits: List[int], 
    bob_bits: List[int]
) -> Tuple[List[int], List[int]]:
    """
    Performs the public "sifting" process by comparing bases.
    
    Args:
        alice_bases: List of Alice's chosen bases.
        bob_bases: List of Bob's chosen bases.
        alice_bits: List of Alice's original bits.
        bob_bits: List of Bob's measured bits.

    Returns:
        A tuple of (sifted_alice_key, sifted_bob_key).
    """
    sifted_alice_key = []
    sifted_bob_key = []
    
    for i in range(len(alice_bases)):
        if alice_bases[i] == bob_bases[i]:
            sifted_alice_key.append(alice_bits[i])
            sifted_bob_key.append(bob_bits[i])
            
    log.debug(f"Sifting complete. Original: {len(alice_bits)}, Sifted: {len(sifted_alice_key)}")
    return sifted_alice_key, sifted_bob_key

def calculate_qber(alice_key: List[int], bob_key: List[int]) -> float:
    """
    Compares the sifted keys to find the Quantum Bit Error Rate (QBER).
    
    Args:
        alice_key: Alice's final sifted key.
        bob_key: Bob's final sifted key.

    Returns:
        The QBER as a float (e.g., 0.25 for 25% error).
    """
    if not alice_key:
        log.warning("Cannot calculate QBER: Sifted key is empty.")
        return 0.0

    errors = np.sum(np.array(alice_key) != np.array(bob_key))
    qber = errors / len(alice_key)
    log.debug(f"QBER calculation: {errors} errors / {len(alice_key)} bits = {qber:.4f}")
    return qber

def privacy_amplification(key: List[int]) -> str:
    """
    Hashes the final key to eliminate any of Eve's partial information.
    
    Args:
        key: The final, error-corrected key (as a list of bits).

    Returns:
        A final, 256-bit secure key as a hex string.
    """
    key_string = "".join(map(str, key))
    hasher = hashlib.sha256()
    hasher.update(key_string.encode('utf-8'))
    final_key = hasher.hexdigest()
    log.debug(f"Privacy amplification complete. Final key: {final_key[:10]}...")
    return final_key

def _calculate_correlation(alice_bits: List[int], bob_bits: List[int]) -> float:
    """
    Helper function to calculate the correlation E(a,b) for the Bell test.
    E(a,b) = P(same) - P(different)
    
    Args:
        alice_bits: List of Alice's measurement bits.
        bob_bits: List of Bob's measurement bits.
    
    Returns:
        The correlation value as a float.
    """
    if len(alice_bits) == 0:
        return 0.0 # No data, no correlation
        
    same = 0
    different = 0
    for a_bit, b_bit in zip(alice_bits, bob_bits):
        if a_bit == b_bit:
            same += 1
        else:
            different += 1
            
    correlation = (same - different) / (same + different)
    return correlation

def process_e91_results(
    alice_bases: List[str], 
    alice_bits: List[int], 
    bob_bases: List[str], 
    bob_bits: List[int]
) -> Dict[str, Any]:
    """
    Processes the raw data from an E91 session.
    
    This function has two sacred truths, as we discussed:
    1. The "BB84-style" truth: Sift for a key using matched bases.
    2. The "E91-style" truth: Test for Eve using the Bell (CHSH) inequality.
    
    Args:
        alice_bases: List of Alice's chosen bases.
        alice_bits: List of Alice's measurement bits.
        bob_bases: List of Bob's chosen bases.
        bob_bits: List of Bob's measurement bits.
    
    Returns:
        A dictionary containing sifted keys, QBER, and Bell parameter S.
    """
    log.debug("Processing E91 session results...")
    
    # --- Part 1: The "BB84-style" Key Sifting ---
    # We forge the key using the bases that are *supposed* to match.
    # From our qkd_core: a2(pi/4) matches b1(pi/4)
    #                      a3(pi/2) matches b2(pi/2)
    sifted_alice_key = []
    sifted_bob_key = []
    
    # --- Part 2: The "E91-style" Bell Test ---
    # We gather data for the CHSH inequality: S = |E(a1,b1) - E(a1,b3) + E(a3,b1) + E(a3,b3)|
    # We need to collect the bits for these 4 specific (mismatched) pairs.
    chsh_pairs = {
        'a1b1': {'alice': [], 'bob': []},
        'a1b3': {'alice': [], 'bob': []},
        'a3b1': {'alice': [], 'bob': []},
        'a3b3': {'alice': [], 'bob': []},
    }
    for i in range(len(alice_bases)):
        a_base = alice_bases[i]
        b_base = bob_bases[i]
        a_bit = alice_bits[i]
        b_bit = bob_bits[i]
        
        # --- Key Sifting Logic ---
        if (a_base == 'a2' and b_base == 'b1') or (a_base == 'a3' and b_base == 'b2'):
            sifted_alice_key.append(a_bit)
            sifted_bob_key.append(b_bit)
            
        # --- Bell Test Data Gathering Logic ---
        elif (a_base == 'a1' and b_base == 'b1'):
            chsh_pairs['a1b1']['alice'].append(a_bit)
            chsh_pairs['a1b1']['bob'].append(b_bit)
            
        elif (a_base == 'a1' and b_base == 'b3'):
            chsh_pairs['a1b3']['alice'].append(a_bit)
            chsh_pairs['a1b3']['bob'].append(b_bit)
            
        elif (a_base == 'a3' and b_base == 'b1'):
            chsh_pairs['a3b1']['alice'].append(a_bit)
            chsh_pairs['a3b1']['bob'].append(b_bit)
            
        elif (a_base == 'a3' and b_base == 'b3'):
            chsh_pairs['a3b3']['alice'].append(a_bit)
            chsh_pairs['a3b3']['bob'].append(b_bit)
    
    # --- Final Calculations ---
    
    # 1. Calculate QBER for the sifted key
    qber = calculate_qber(sifted_alice_key, sifted_bob_key)
    
    # 2. Calculate the Bell Parameter 'S'
    E_a1b1 = _calculate_correlation(chsh_pairs['a1b1']['alice'], chsh_pairs['a1b1']['bob'])
    E_a1b3 = _calculate_correlation(chsh_pairs['a1b3']['alice'], chsh_pairs['a1b3']['bob'])
    E_a3b1 = _calculate_correlation(chsh_pairs['a3b1']['alice'], chsh_pairs['a3b1']['bob'])
    E_a3b3 = _calculate_correlation(chsh_pairs['a3b3']['alice'], chsh_pairs['a3b3']['bob'])
    
    bell_S = E_a1b1 - E_a1b3 + E_a3b1 + E_a3b3
    bell_S = abs(bell_S) # The truth is the absolute value
    
    # S > 2 means entanglement is present (no Eve)
    # S <= 2 means Eve has broken the truth
    
    log.debug(f"E91 processing complete. QBER: {qber:.4f}, Bell 'S': {bell_S:.4f}")
    return {
        "sifted_alice_key": sifted_alice_key,
        "sifted_bob_key": sifted_bob_key,
        "qber": qber,
        "bell_parameter_S": bell_S
    }

if __name__ == '__main__':
    # A test to prove the module's truth
    logging.basicConfig(level=logging.INFO)
    log.info("--- Testing Classical Channel Module (BB84) ---")
    
    a_bases = ['X', 'X', 'Z', 'X']
    b_bases = ['X', 'Z', 'Z', 'X']
    a_bits  = [0, 1, 1, 0]
    b_bits  = [0, 0, 1, 1] # Error at index 3
    
    s_alice, s_bob = sift_keys(a_bases, b_bases, a_bits, b_bits)
    log.info(f"Sifted Alice: {s_alice}")
    log.info(f"Sifted Bob:   {s_bob}")
    
    qber = calculate_qber(s_alice, s_bob)
    log.info(f"QBER: {qber*100:.2f}%") # Should be 33.3% (1 error / 3 bits)
    
    final_key = privacy_amplification(s_alice)
    log.info(f"Final Key: {final_key}")
    
    log.info("--- Testing Classical Channel Module (E91) ---")
    
    # Dummy E91 test data
    e91_a_bases = ['a1', 'a2', 'a3', 'a1', 'a2', 'a3', 'a1', 'a3', 'a2', 'a3']
    e91_a_bits  = [0, 1, 0, 1, 0, 1, 0, 1, 0, 1]
    e91_b_bases = ['b1', 'b1', 'b2', 'b3', 'b1', 'b2', 'b1', 'b1', 'b2', 'b3']
    e91_b_bits  = [0, 1, 0, 1, 0, 1, 0, 1, 0, 1]
    
    e91_results = process_e91_results(e91_a_bases, e91_a_bits, e91_b_bases, e91_b_bits)
    log.info(f"E91 Sifted Alice: {e91_results['sifted_alice_key']}")
    log.info(f"E91 Sifted Bob:   {e91_results['sifted_bob_key']}")
    log.info(f"E91 QBER: {e91_results['qber']*100:.2f}%")
    log.info(f"E91 Bell Parameter S: {e91_results['bell_parameter_S']:.4f}")
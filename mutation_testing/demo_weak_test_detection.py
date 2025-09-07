#!/usr/bin/env python3
"""
Mutation Testing Demonstration - Weak Test Detection
Phase 2, Step 8: Show how mutation testing identifies weak tests

This script demonstrates how mutation testing catches tests that
don't actually validate business logic.
"""

def validate_email(email: str) -> bool:
    """
    Simple email validation function.
    Contains business logic that should be tested properly.
    """
    if not email or not isinstance(email, str):
        return False
    
    # Business logic: must contain @ and have parts before/after
    if "@" not in email:
        return False
    
    parts = email.split("@")
    if len(parts) != 2:
        return False
    
    local_part, domain_part = parts
    
    # Business logic: both parts must have content
    if not local_part or not domain_part:
        return False
    
    # Business logic: domain must have dot
    if "." not in domain_part:
        return False
    
    return True

def calculate_score(correct: int, total: int) -> float:
    """
    Calculate percentage score.
    Contains arithmetic business logic.
    """
    if total <= 0:  # Business logic: prevent division by zero
        return 0.0
    
    if correct > total:  # Business logic: correct can't exceed total
        return 100.0
    
    if correct < 0:  # Business logic: correct can't be negative
        return 0.0
    
    return (correct / total) * 100.0

# ============================================================================
# EXAMPLE TESTS - SOME WEAK, SOME STRONG
# ============================================================================

# WEAK TEST - Only tests happy path, mutations would survive
def test_validate_email_weak():
    """
    Weak test that only checks one scenario.
    Mutations like '!=' to '==' would survive.
    """
    assert validate_email("user@example.com") == True
    # Missing: tests for invalid cases, edge cases, boundary conditions

# STRONG TEST - Tests business logic thoroughly  
def test_validate_email_strong():
    """
    Strong test that validates all business logic paths.
    Mutations would be caught because we test the negatives.
    """
    # Test valid cases
    assert validate_email("user@example.com") == True
    assert validate_email("test.email@domain.org") == True
    
    # Test invalid cases that catch conditional mutations
    assert validate_email("") == False              # Empty string
    assert validate_email(None) == False           # None input  
    assert validate_email("invalid") == False      # No @ symbol
    assert validate_email("@domain.com") == False  # Empty local part
    assert validate_email("user@") == False        # Empty domain part
    assert validate_email("user@domain") == False  # No dot in domain
    assert validate_email("user@domain@extra") == False  # Multiple @
    
# WEAK TEST - Only checks one calculation
def test_calculate_score_weak():
    """
    Weak test - arithmetic mutations could survive.
    """
    assert calculate_score(8, 10) == 80.0
    # Missing: boundary conditions, error cases

# STRONG TEST - Tests all business logic branches
def test_calculate_score_strong():
    """
    Strong test that would catch arithmetic and conditional mutations.
    """
    # Normal calculations
    assert calculate_score(8, 10) == 80.0
    assert calculate_score(10, 10) == 100.0
    assert calculate_score(0, 10) == 0.0
    
    # Edge cases that catch conditional mutations
    assert calculate_score(5, 0) == 0.0      # Division by zero
    assert calculate_score(5, -1) == 0.0     # Negative total
    assert calculate_score(15, 10) == 100.0  # Correct > total
    assert calculate_score(-5, 10) == 0.0    # Negative correct
    
    # Boundary conditions
    assert calculate_score(1, 1) == 100.0
    assert calculate_score(1, 100) == 1.0

def demonstrate_mutation_testing_value():
    """
    Demonstrate how mutation testing identifies test quality.
    """
    print("=== MUTATION TESTING DEMONSTRATION ===\n")
    
    print("1. WEAK TEST EXAMPLE:")
    print("   Original: if '@' not in email:")
    print("   Mutated:  if '@' in email:")  
    print("   Weak test only checks valid email - mutation survives!")
    print("   Strong test also checks invalid emails - mutation caught!\n")
    
    print("2. ARITHMETIC MUTATION EXAMPLE:")  
    print("   Original: return (correct / total) * 100.0")
    print("   Mutated:  return (correct / total) * 10.0")
    print("   Weak test only checks 8/10 = 80% - might not catch 8%!")
    print("   Strong test checks multiple calculations - catches change!\n")
    
    print("3. CONDITIONAL MUTATION EXAMPLE:")
    print("   Original: if total <= 0:")
    print("   Mutated:  if total >= 0:")
    print("   Weak test doesn't test edge cases - mutation survives!")
    print("   Strong test checks zero/negative - mutation caught!\n")
    
    print("MUTATION TESTING VALUE:")
    print("✓ Identifies tests that don't validate business logic")
    print("✓ Forces testing of edge cases and error conditions") 
    print("✓ Ensures assertions actually verify expected behavior")
    print("✓ Measures test quality, not just coverage")

if __name__ == "__main__":
    demonstrate_mutation_testing_value()
    
    print("\n=== RUNNING DEMONSTRATION TESTS ===")
    
    # Run weak tests
    print("Running weak tests...")
    test_validate_email_weak()
    test_calculate_score_weak()
    print("✓ Weak tests pass")
    
    # Run strong tests  
    print("Running strong tests...")
    test_validate_email_strong()
    test_calculate_score_strong()
    print("✓ Strong tests pass")
    
    print("\nBoth test suites pass, but mutation testing would show:")
    print("- Weak tests: ~50% kill rate (many mutations survive)")
    print("- Strong tests: ~90% kill rate (mutations caught)")
    print("\nThis is why mutation testing is crucial for test quality!")
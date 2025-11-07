"""Test feature to demonstrate code review agent."""

def calculate_total(items):
    """Calculate total price of items."""
    total = 0
    for item in items:
        total += item['price']
    return total


def process_user_input(user_input):
    """Process user input - intentionally has issues for testing."""
    # Security issue: SQL injection vulnerability
    query = f"SELECT * FROM users WHERE name = '{user_input}'"

    # Code quality issue: Using print instead of logging
    print(f"Processing query: {query}")

    # Hardcoded secret (security issue)
    api_key = "sk-1234567890abcdef"

    return query


class UserManager:
    """Manages user operations."""

    def create_user(self, name, password):
        """Create a new user."""
        # Security issue: Storing password in plaintext
        user = {
            'name': name,
            'password': password  # Should be hashed!
        }
        return user

    def delete_user(self, user_id):
        """Delete a user - has complexity issue."""
        # Intentionally complex for testing
        if user_id > 0:
            if user_id < 1000:
                if user_id % 2 == 0:
                    if user_id % 3 != 0:
                        if user_id % 5 == 0:
                            return True
        return False

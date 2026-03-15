import pandas as pd
import random
import uuid

def generate_data(n=1000):
    data = []
    statuses = ['active', 'inactive', 'suspended', 'pending']
    
    for i in range(1, n + 1):
        # Normal data
        name = f"User_{i}"
        age = random.randint(18, 80)
        email = f"user_{i}@example.com"
        status = random.choice(statuses)
        salary = random.randint(30000, 150000)
        
        # Inject deliberate anomalies
        if i % 50 == 0:
            age = random.randint(-100, -1) # Negative age
        elif i % 73 == 0:
            email = f"invalid_email_{i}.com" # Bad email format
        elif i % 101 == 0:
            salary = random.randint(1000000, 5000000) # Outlier salary
        elif i % 125 == 0:
            status = None # Missing status
        elif i % 150 == 0:
            age = random.randint(150, 250) # Impossible age
            
        data.append({
            "id": i,
            "name": name,
            "age": age,
            "email": email,
            "status": status,
            "salary": salary
        })
    
    df = pd.DataFrame(data)
    df.to_csv("large_test_data.csv", index=False)
    print(f"Generated {n} rows in large_test_data.csv")

if __name__ == "__main__":
    generate_data(20)

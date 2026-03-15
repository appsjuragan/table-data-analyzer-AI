with open("test_output.log", "rb") as f:
    content = f.read().decode('utf-16')
    print(content)

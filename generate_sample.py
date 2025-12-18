import random
import string

def gen_line(word=None):
    words = []
    for _ in range(50):
        if random.random() < 0.02 and word:
            words.append(word)
        else:
            words.append(''.join(random.choices(string.ascii_lowercase, k=random.randint(3,8))))
    return ' '.join(words)

def generate(filename="sample_big.txt", lines=20000, keyword="parallel"):
    with open(filename, "w", encoding="utf-8") as f:
        for i in range(lines):
            if random.random() < 0.01:
                f.write(gen_line(word=keyword) + "\n")
            else:
                f.write(gen_line() + "\n")
    print("Generated", filename)

if __name__ == "__main__":
    generate()

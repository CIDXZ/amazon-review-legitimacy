import tkinter as tk
from tkinter import scrolledtext, simpledialog, messagebox, Toplevel
from tkinter import ttk
from collections import Counter
import re
import nltk
from nltk.corpus import stopwords, wordnet
from transformers import pipeline
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time

# Download NLTK data
nltk.download('stopwords')
nltk.download('wordnet')

stop_words = set(stopwords.words('english'))

# Pre-trained model for semantic similarity
nlp = pipeline('feature-extraction', model='bert-base-uncased')


def get_related_terms(keyword):
    synonyms = set()
    for syn in wordnet.synsets(keyword):
        for lemma in syn.lemmas():
            synonyms.add(lemma.name())
    return list(synonyms)


def preprocess_text(text):
    text = re.sub(r'[^a-zA-Z\s]', '', text)
    text = text.lower()
    text = ' '.join(word for word in text.split() if word not in stop_words)
    return text


def get_semantic_similarity_score(text1, text2):
    features1 = nlp(text1)[0]
    features2 = nlp(text2)[0]

    def cosine_similarity(vec1, vec2):
        dot_product = sum(a * b for a, b in zip(vec1, vec2))
        norm1 = sum(a * a for a in vec1) ** 0.5
        norm2 = sum(b * b for b in vec2) ** 0.5
        return dot_product / (norm1 * norm2)

    return cosine_similarity(features1[0], features2[0])


def analyze_semantic_similarity(review, product_keywords):
    score = 0
    review_processed = preprocess_text(review)
    for keyword in product_keywords:
        keyword_processed = preprocess_text(keyword)
        similarity = get_semantic_similarity_score(review_processed, keyword_processed)
        score += similarity
    return score / len(product_keywords) if product_keywords else 0


def scrape_amazon_reviews(url):
    reviews_data = []
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service)
    driver.get(url)
    time.sleep(3)

    try:
        # Extract product name
        product_name_element = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.ID, 'productTitle'))
        )
        product_name = product_name_element.text
        print(f"Product Name: {product_name}")

        # Split product name into individual words
        product_words = product_name.split()
        product_keywords = set()

        # Generate synonyms for each word in the product name
        for word in product_words:
            synonyms = get_related_terms(word)
            product_keywords.update(synonyms)
        product_keywords.add(product_name)  # Include the product name itself

        while True:
            reviews_section = WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.ID, 'reviewsMedley'))
            )
            actions = ActionChains(driver)
            actions.move_to_element(reviews_section).perform()
            time.sleep(2)

            review_elements = driver.find_elements(By.CSS_SELECTOR, '.review')

            for review_element in review_elements:
                try:
                    review_text = review_element.find_element(By.CSS_SELECTOR, '.review-text-content').text
                    review_title = review_element.find_element(By.CSS_SELECTOR, '.review-title').text
                    reviewer_name = review_element.find_element(By.CSS_SELECTOR, '.a-profile-name').text
                    star_rating = float(review_element.find_element(By.CSS_SELECTOR, '.review-rating').get_attribute('innerText').split()[0])
                    verified_purchase = review_element.find_elements(By.XPATH, ".//span[@data-hook='avp-badge-linkless']")
                    legitimacy_score = 100 if verified_purchase else analyze_semantic_similarity(preprocess_text(review_text), product_keywords) * 100

                    review_data = {
                        'Reviewer': reviewer_name,
                        'Rating': star_rating,
                        'Title': review_title,
                        'Review': review_text,
                        'Legitimacy': legitimacy_score,
                        'Verified': bool(verified_purchase)
                    }
                    reviews_data.append(review_data)
                except Exception as e:
                    print(f"An error occurred while extracting a review: {e}")

            try:
                next_button = WebDriverWait(driver, 10).until(
                    EC.element_to_be_clickable((By.CSS_SELECTOR, '.a-last a'))
                )
                next_button.click()
                time.sleep(3)
            except:
                break
    except Exception as e:
        print(f"An error occurred: {e}")
    finally:
        driver.quit()

    return reviews_data


def show_full_review(review_data):
    full_review_window = Toplevel()
    full_review_window.title("Full Review")

    text = f"Reviewer: {review_data['Reviewer']}\n" \
           f"Rating: {review_data['Rating']}\n" \
           f"Title: {review_data['Title']}\n" \
           f"Review: {review_data['Review']}\n" \
           f"Legitimacy Score: {review_data['Legitimacy']:.2f}%\n" \
           f"Verified Purchase: {'Yes' if review_data['Verified'] else 'No'}"

    review_label = tk.Label(full_review_window, text=text, wraplength=500, justify=tk.LEFT)
    review_label.pack(padx=20, pady=20)


def on_double_click(event, tree, reviews_data):
    selected_item = tree.selection()[0]
    review_index = tree.index(selected_item)
    selected_review = reviews_data[review_index]
    show_full_review(selected_review)


def display_reviews_in_tkinter(reviews_data):
    root = tk.Tk()
    root.title("Amazon Reviews")
    root.geometry("1200x800")
    root.configure(bg="#f0f0f0")

    title_label = tk.Label(root, text="Amazon Reviews", font=("Helvetica", 24, "bold"), pady=10, bg="#336699", fg="white")
    title_label.pack(fill=tk.X)

    # Frame for statistics
    stats_frame = tk.Frame(root, bg="#f0f0f0")
    stats_frame.pack(fill=tk.X, padx=20, pady=10)

    stats_label = tk.Label(stats_frame, text="Review Statistics", font=("Helvetica", 18, "bold"), bg="#f0f0f0")
    stats_label.pack(anchor="w")

    stats_text = tk.Text(stats_frame, height=10, width=100, wrap=tk.WORD, font=("Arial", 12), bg="white", fg="black")
    stats_text.pack(padx=10, pady=10, fill=tk.BOTH, expand=True)

    total_reviews = len(reviews_data)
    real_reviews = sum(1 for review in reviews_data if review['Verified'])
    fake_reviews = total_reviews - real_reviews
    legitimacy_scores = [review['Legitimacy'] for review in reviews_data]
    total_legitimacy = sum(legitimacy_scores) / len(reviews_data) if reviews_data else 0
    average_rating = sum(review['Rating'] for review in reviews_data) / len(reviews_data) if reviews_data else 0

    common_phrases = Counter()
    for review in reviews_data:
        review_text = review['Review']
        review_text = preprocess_text(review_text)
        common_phrases.update(review_text.split())

    stats_text.insert(tk.END, f"Total Reviews: {total_reviews}\n")
    stats_text.insert(tk.END, f"Real Reviews: {real_reviews}\n")
    stats_text.insert(tk.END, f"Fake Reviews: {fake_reviews}\n")
    stats_text.insert(tk.END, f"Total Legitimacy: {total_legitimacy:.2f}%\n")
    stats_text.insert(tk.END, f"Average Star Rating: {average_rating:.2f}\n")
    stats_text.insert(tk.END, "\nCommon Phrases:\n")
    for phrase, count in common_phrases.most_common(5):
        stats_text.insert(tk.END, f"{phrase}: {count} mentions\n")

    # Frame for detailed reviews
    reviews_frame = tk.Frame(root, bg="#f0f0f0")
    reviews_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)

    reviews_label = tk.Label(reviews_frame, text="Detailed Reviews", font=("Helvetica", 18, "bold"), bg="#f0f0f0")
    reviews_label.pack(anchor="w")

    reviews_tree = ttk.Treeview(reviews_frame, columns=("Reviewer", "Rating", "Title", "Review", "Legitimacy", "Verified"), show='headings', height=15)
    reviews_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

    # Define columns
    reviews_tree.heading("Reviewer", text="Reviewer")
    reviews_tree.heading("Rating", text="Rating")
    reviews_tree.heading("Title", text="Title")
    reviews_tree.heading("Review", text="Review")
    reviews_tree.heading("Legitimacy", text="Legitimacy")
    reviews_tree.heading("Verified", text="Verified")

    # Add scrollbar
    scrollbar = tk.Scrollbar(reviews_frame, orient=tk.VERTICAL, command=reviews_tree.yview)
    scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
    reviews_tree.configure(yscrollcommand=scrollbar.set)

    # Insert reviews into treeview
    for review in reviews_data:
        reviews_tree.insert("", tk.END, values=(
            review['Reviewer'],
            review['Rating'],
            review['Title'],
            review['Review'][:30] + "...",
            f"{review['Legitimacy']:.2f}%",
            "Yes" if review['Verified'] else "No"
        ))

    reviews_tree.bind("<Double-1>", lambda event: on_double_click(event, reviews_tree, reviews_data))

    root.mainloop()


if __name__ == "__main__":
    url = simpledialog.askstring("Input", "Enter the Amazon product URL:")
    reviews = scrape_amazon_reviews(url)
    display_reviews_in_tkinter(reviews)

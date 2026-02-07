#!/usr/bin/env python3
"""
TaxGenius Backend API Testing Suite
Tests the expanded API with State & Local tax features
"""

import requests
import json
import sys
from typing import Dict, List, Any

# Backend URL from environment
BACKEND_URL = "https://taxlearn.preview.emergentagent.com/api"

class TaxGeniusAPITester:
    def __init__(self):
        self.results = []
        self.total_tests = 0
        self.passed_tests = 0
        
    def log_result(self, test_name: str, success: bool, message: str, details: Any = None):
        """Log test result"""
        self.total_tests += 1
        if success:
            self.passed_tests += 1
            
        result = {
            "test": test_name,
            "success": success,
            "message": message,
            "details": details
        }
        self.results.append(result)
        
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status}: {test_name}")
        print(f"   {message}")
        if details and not success:
            print(f"   Details: {details}")
        print()

    def test_api_stats(self):
        """Test GET /api/stats - Should show 16 categories total"""
        try:
            response = requests.get(f"{BACKEND_URL}/stats", timeout=10)
            
            if response.status_code == 404:
                self.log_result(
                    "GET /api/stats", 
                    False, 
                    "Endpoint not implemented - returns 404",
                    {"status_code": response.status_code}
                )
                return
                
            if response.status_code != 200:
                self.log_result(
                    "GET /api/stats", 
                    False, 
                    f"HTTP {response.status_code}: {response.text}",
                    {"status_code": response.status_code}
                )
                return
                
            data = response.json()
            total_categories = data.get('total_categories', 0)
            
            if total_categories == 16:
                self.log_result(
                    "GET /api/stats", 
                    True, 
                    f"Returns correct total of 16 categories",
                    data
                )
            else:
                self.log_result(
                    "GET /api/stats", 
                    False, 
                    f"Expected 16 categories, got {total_categories}",
                    data
                )
                
        except requests.exceptions.RequestException as e:
            self.log_result("GET /api/stats", False, f"Request failed: {str(e)}")

    def test_categories_all(self):
        """Test GET /api/categories - Should return all 16 categories"""
        try:
            response = requests.get(f"{BACKEND_URL}/categories", timeout=10)
            
            if response.status_code != 200:
                self.log_result(
                    "GET /api/categories (all)", 
                    False, 
                    f"HTTP {response.status_code}: {response.text}",
                    {"status_code": response.status_code}
                )
                return
                
            categories = response.json()
            
            if len(categories) == 16:
                # Check for State & Local categories
                state_local_cats = [cat for cat in categories if cat.get('region') == 'state_local']
                expected_state_local = ['state_income_tax', 'sales_tax', 'property_tax', 'state_credits']
                found_state_local = [cat['id'] for cat in state_local_cats]
                
                if len(state_local_cats) == 4 and all(cat_id in found_state_local for cat_id in expected_state_local):
                    self.log_result(
                        "GET /api/categories (all)", 
                        True, 
                        f"Returns all 16 categories including 4 State & Local categories",
                        {"total": len(categories), "state_local": found_state_local}
                    )
                else:
                    self.log_result(
                        "GET /api/categories (all)", 
                        False, 
                        f"Missing State & Local categories. Found: {found_state_local}",
                        {"expected": expected_state_local, "found": found_state_local}
                    )
            else:
                self.log_result(
                    "GET /api/categories (all)", 
                    False, 
                    f"Expected 16 categories, got {len(categories)}",
                    {"count": len(categories)}
                )
                
        except requests.exceptions.RequestException as e:
            self.log_result("GET /api/categories (all)", False, f"Request failed: {str(e)}")

    def test_categories_state_local_filter(self):
        """Test GET /api/categories?region=state_local"""
        try:
            response = requests.get(f"{BACKEND_URL}/categories?region=state_local", timeout=10)
            
            if response.status_code != 200:
                self.log_result(
                    "GET /api/categories?region=state_local", 
                    False, 
                    f"HTTP {response.status_code}: {response.text}",
                    {"status_code": response.status_code}
                )
                return
                
            categories = response.json()
            expected_categories = ['state_income_tax', 'sales_tax', 'property_tax', 'state_credits']
            found_categories = [cat['id'] for cat in categories]
            
            if len(categories) == 4 and all(cat_id in found_categories for cat_id in expected_categories):
                self.log_result(
                    "GET /api/categories?region=state_local", 
                    True, 
                    f"Returns 4 State & Local categories: {found_categories}",
                    categories
                )
            else:
                self.log_result(
                    "GET /api/categories?region=state_local", 
                    False, 
                    f"Expected 4 State & Local categories, got {len(categories)}",
                    {"expected": expected_categories, "found": found_categories}
                )
                
        except requests.exceptions.RequestException as e:
            self.log_result("GET /api/categories?region=state_local", False, f"Request failed: {str(e)}")

    def test_quiz_state_income_tax(self):
        """Test GET /api/quiz/state_income_tax?count=3"""
        try:
            response = requests.get(f"{BACKEND_URL}/quiz/state_income_tax?count=3", timeout=10)
            
            if response.status_code != 200:
                self.log_result(
                    "GET /api/quiz/state_income_tax", 
                    False, 
                    f"HTTP {response.status_code}: {response.text}",
                    {"status_code": response.status_code}
                )
                return
                
            data = response.json()
            questions = data.get('questions', [])
            
            if len(questions) == 3:
                # Verify questions are from state_income_tax category
                all_correct_category = all(q.get('category') == 'state_income_tax' for q in questions)
                if all_correct_category:
                    self.log_result(
                        "GET /api/quiz/state_income_tax", 
                        True, 
                        f"Returns 3 state income tax questions",
                        {"question_count": len(questions), "category": "state_income_tax"}
                    )
                else:
                    self.log_result(
                        "GET /api/quiz/state_income_tax", 
                        False, 
                        f"Questions not from correct category",
                        {"questions": [q.get('category') for q in questions]}
                    )
            else:
                self.log_result(
                    "GET /api/quiz/state_income_tax", 
                    False, 
                    f"Expected 3 questions, got {len(questions)}",
                    {"question_count": len(questions)}
                )
                
        except requests.exceptions.RequestException as e:
            self.log_result("GET /api/quiz/state_income_tax", False, f"Request failed: {str(e)}")

    def test_quiz_sales_tax(self):
        """Test GET /api/quiz/sales_tax?count=3"""
        try:
            response = requests.get(f"{BACKEND_URL}/quiz/sales_tax?count=3", timeout=10)
            
            if response.status_code != 200:
                self.log_result(
                    "GET /api/quiz/sales_tax", 
                    False, 
                    f"HTTP {response.status_code}: {response.text}",
                    {"status_code": response.status_code}
                )
                return
                
            data = response.json()
            questions = data.get('questions', [])
            
            if len(questions) == 3:
                all_correct_category = all(q.get('category') == 'sales_tax' for q in questions)
                if all_correct_category:
                    self.log_result(
                        "GET /api/quiz/sales_tax", 
                        True, 
                        f"Returns 3 sales tax questions",
                        {"question_count": len(questions), "category": "sales_tax"}
                    )
                else:
                    self.log_result(
                        "GET /api/quiz/sales_tax", 
                        False, 
                        f"Questions not from correct category",
                        {"questions": [q.get('category') for q in questions]}
                    )
            else:
                self.log_result(
                    "GET /api/quiz/sales_tax", 
                    False, 
                    f"Expected 3 questions, got {len(questions)}",
                    {"question_count": len(questions)}
                )
                
        except requests.exceptions.RequestException as e:
            self.log_result("GET /api/quiz/sales_tax", False, f"Request failed: {str(e)}")

    def test_flashcards_property_tax(self):
        """Test GET /api/flashcards/property_tax?count=3"""
        try:
            response = requests.get(f"{BACKEND_URL}/flashcards/property_tax?count=3", timeout=10)
            
            if response.status_code == 404:
                self.log_result(
                    "GET /api/flashcards/property_tax", 
                    False, 
                    "Flashcards endpoint not implemented - returns 404",
                    {"status_code": response.status_code}
                )
                return
                
            if response.status_code != 200:
                self.log_result(
                    "GET /api/flashcards/property_tax", 
                    False, 
                    f"HTTP {response.status_code}: {response.text}",
                    {"status_code": response.status_code}
                )
                return
                
            data = response.json()
            flashcards = data.get('flashcards', [])
            
            if len(flashcards) == 3:
                # Check flashcard format (should have front/back with nested answer and explanation)
                valid_format = all(
                    'front' in card and 'back' in card and 
                    isinstance(card['back'], dict) and
                    'answer' in card['back'] and 'explanation' in card['back']
                    for card in flashcards
                )
                if valid_format:
                    self.log_result(
                        "GET /api/flashcards/property_tax", 
                        True, 
                        f"Returns 3 property tax flashcards with correct format",
                        {"flashcard_count": len(flashcards)}
                    )
                else:
                    self.log_result(
                        "GET /api/flashcards/property_tax", 
                        False, 
                        f"Flashcards missing required fields (front/back with nested answer/explanation)",
                        {"sample_card": flashcards[0] if flashcards else None}
                    )
            else:
                self.log_result(
                    "GET /api/flashcards/property_tax", 
                    False, 
                    f"Expected 3 flashcards, got {len(flashcards)}",
                    {"flashcard_count": len(flashcards)}
                )
                
        except requests.exceptions.RequestException as e:
            self.log_result("GET /api/flashcards/property_tax", False, f"Request failed: {str(e)}")

    def test_flashcards_random(self):
        """Test GET /api/flashcards?count=5 - Random flashcards from all categories"""
        try:
            response = requests.get(f"{BACKEND_URL}/flashcards?count=5", timeout=10)
            
            if response.status_code == 404:
                self.log_result(
                    "GET /api/flashcards (random)", 
                    False, 
                    "Flashcards endpoint not implemented - returns 404",
                    {"status_code": response.status_code}
                )
                return
                
            if response.status_code != 200:
                self.log_result(
                    "GET /api/flashcards (random)", 
                    False, 
                    f"HTTP {response.status_code}: {response.text}",
                    {"status_code": response.status_code}
                )
                return
                
            data = response.json()
            flashcards = data.get('flashcards', [])
            
            if len(flashcards) == 5:
                # Check if flashcards are from different categories (should be random)
                categories = [card.get('category') for card in flashcards]
                self.log_result(
                    "GET /api/flashcards (random)", 
                    True, 
                    f"Returns 5 random flashcards from categories: {set(categories)}",
                    {"flashcard_count": len(flashcards), "categories": categories}
                )
            else:
                self.log_result(
                    "GET /api/flashcards (random)", 
                    False, 
                    f"Expected 5 flashcards, got {len(flashcards)}",
                    {"flashcard_count": len(flashcards)}
                )
                
        except requests.exceptions.RequestException as e:
            self.log_result("GET /api/flashcards (random)", False, f"Request failed: {str(e)}")

    def test_audio_state_income_tax(self):
        """Test GET /api/audio/state_income_tax"""
        try:
            response = requests.get(f"{BACKEND_URL}/audio/state_income_tax", timeout=10)
            
            if response.status_code != 200:
                self.log_result(
                    "GET /api/audio/state_income_tax", 
                    False, 
                    f"HTTP {response.status_code}: {response.text}",
                    {"status_code": response.status_code}
                )
                return
                
            data = response.json()
            
            # Check if audio content has required fields
            required_fields = ['title', 'content']
            has_required_fields = all(field in data for field in required_fields)
            
            if has_required_fields:
                content_length = len(data.get('content', ''))
                if content_length > 100:  # Substantial content for TTS
                    self.log_result(
                        "GET /api/audio/state_income_tax", 
                        True, 
                        f"Returns state income tax audio content ({content_length} chars)",
                        {"title": data.get('title')}
                    )
                else:
                    self.log_result(
                        "GET /api/audio/state_income_tax", 
                        False, 
                        f"Audio content too short ({content_length} chars)",
                        data
                    )
            else:
                self.log_result(
                    "GET /api/audio/state_income_tax", 
                    False, 
                    f"Missing required fields",
                    {"required": required_fields, "data": data}
                )
                
        except requests.exceptions.RequestException as e:
            self.log_result("GET /api/audio/state_income_tax", False, f"Request failed: {str(e)}")

    def test_questions_batch(self):
        """Test POST /api/questions/batch with ["sit1", "st1", "pt1"]"""
        try:
            payload = ["sit1", "st1", "pt1"]  # Send list directly, not wrapped in object
            response = requests.post(
                f"{BACKEND_URL}/questions/batch", 
                json=payload,
                headers={"Content-Type": "application/json"},
                timeout=10
            )
            
            if response.status_code == 404:
                self.log_result(
                    "POST /api/questions/batch", 
                    False, 
                    "Batch questions endpoint not implemented - returns 404",
                    {"status_code": response.status_code}
                )
                return
                
            if response.status_code != 200:
                self.log_result(
                    "POST /api/questions/batch", 
                    False, 
                    f"HTTP {response.status_code}: {response.text}",
                    {"status_code": response.status_code, "payload": payload}
                )
                return
                
            data = response.json()
            questions = data.get('questions', [])
            
            if len(questions) == 3:
                # Verify we got the right questions
                question_ids = [q.get('id') for q in questions]
                expected_ids = ["sit1", "st1", "pt1"]
                
                if all(qid in question_ids for qid in expected_ids):
                    self.log_result(
                        "POST /api/questions/batch", 
                        True, 
                        f"Returns 3 questions for batch lookup: {question_ids}",
                        {"question_ids": question_ids}
                    )
                else:
                    self.log_result(
                        "POST /api/questions/batch", 
                        False, 
                        f"Wrong questions returned. Expected: {expected_ids}, Got: {question_ids}",
                        {"expected": expected_ids, "received": question_ids}
                    )
            else:
                self.log_result(
                    "POST /api/questions/batch", 
                    False, 
                    f"Expected 3 questions, got {len(questions)}",
                    {"question_count": len(questions)}
                )
                
        except requests.exceptions.RequestException as e:
            self.log_result("POST /api/questions/batch", False, f"Request failed: {str(e)}")

    def test_total_questions_count(self):
        """Verify total questions should be 160 (16 categories × 10 questions each)"""
        try:
            # Test by getting all categories and checking question counts
            response = requests.get(f"{BACKEND_URL}/categories", timeout=10)
            
            if response.status_code != 200:
                self.log_result(
                    "Total Questions Count Verification", 
                    False, 
                    f"Cannot verify - categories endpoint failed: HTTP {response.status_code}",
                    {"status_code": response.status_code}
                )
                return
                
            categories = response.json()
            total_questions = sum(cat.get('question_count', 0) for cat in categories)
            
            if total_questions == 160:
                self.log_result(
                    "Total Questions Count Verification", 
                    True, 
                    f"Correct total of 160 questions (16 categories × 10 each)",
                    {"total_questions": total_questions, "categories": len(categories)}
                )
            else:
                self.log_result(
                    "Total Questions Count Verification", 
                    False, 
                    f"Expected 160 questions, calculated {total_questions}",
                    {"total_questions": total_questions, "categories": len(categories)}
                )
                
        except requests.exceptions.RequestException as e:
            self.log_result("Total Questions Count Verification", False, f"Request failed: {str(e)}")

    def run_all_tests(self):
        """Run all tests"""
        print("🧪 TaxGenius API Testing Suite - State & Local Tax Features")
        print("=" * 60)
        print()
        
        # Test all endpoints from the review request
        self.test_api_stats()
        self.test_categories_all()
        self.test_categories_state_local_filter()
        self.test_quiz_state_income_tax()
        self.test_quiz_sales_tax()
        self.test_flashcards_property_tax()
        self.test_flashcards_random()
        self.test_audio_state_income_tax()
        self.test_questions_batch()
        self.test_total_questions_count()
        
        # Summary
        print("=" * 60)
        print(f"📊 TEST SUMMARY: {self.passed_tests}/{self.total_tests} tests passed")
        print()
        
        # Failed tests summary
        failed_tests = [r for r in self.results if not r['success']]
        if failed_tests:
            print("❌ FAILED TESTS:")
            for test in failed_tests:
                print(f"   • {test['test']}: {test['message']}")
        else:
            print("✅ All tests passed!")
            
        return self.passed_tests == self.total_tests

if __name__ == "__main__":
    tester = TaxGeniusAPITester()
    success = tester.run_all_tests()
    sys.exit(0 if success else 1)
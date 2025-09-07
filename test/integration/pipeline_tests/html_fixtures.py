"""
HTML fixtures for pipeline integration tests.

Provides realistic Telegram HTML content for testing the complete data pipeline.
Focused on creating test data that closely resembles real-world Telegram exports
with proper conversation flow and semantic content.

GL-RDD Compliance: < 200 lines, single responsibility (test fixtures).
"""
import tempfile
from pathlib import Path
from typing import Any

import pytest


class TelegramHTMLFixtures:
    """Factory for creating realistic Telegram HTML test data."""

    @pytest.fixture
    def sample_telegram_html(self):
        """Create a realistic Telegram HTML file for testing."""
        html_content = """
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>Test Chat Export</title>
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
</head>
<body>
    <div class="page_wrap">
        <div class="page_header">
            <div class="content">
                <div class="text bold">Test Chat</div>
                <div class="details">Export created at 2023-12-01</div>
            </div>
        </div>
        
        <div class="page_body chat">
            <div class="history">
                <!-- Message 1: Python discussion -->
                <div class="message default clearfix">
                    <div class="pull_left userpic_wrap">
                        <div class="userpic userpic1" style="width: 42px; height: 42px;">
                            <div class="initials">AL</div>
                        </div>
                    </div>
                    <div class="body">
                        <div class="from_name">Alice Johnson</div>
                        <div class="text">
                            I'm working on a machine learning project with Python. 
                            Does anyone have experience with scikit-learn for classification tasks?
                        </div>
                        <div class="date" title="01.12.2023 10:15:32">Dec 1, 2023 at 10:15</div>
                    </div>
                </div>

                <!-- Message 2: Expert response -->
                <div class="message default clearfix">
                    <div class="pull_left userpic_wrap">
                        <div class="userpic userpic2" style="width: 42px; height: 42px;">
                            <div class="initials">BS</div>
                        </div>
                    </div>
                    <div class="body">
                        <div class="from_name">Bob Smith</div>
                        <div class="text">
                            Yes! I've used scikit-learn extensively. For classification, 
                            RandomForestClassifier and SVM work great. What kind of data 
                            are you working with? Text, numerical, or mixed?
                        </div>
                        <div class="date" title="01.12.2023 10:18:15">Dec 1, 2023 at 10:18</div>
                    </div>
                </div>

                <!-- Message 3: Follow-up with technical details -->
                <div class="message default clearfix">
                    <div class="pull_left userpic_wrap">
                        <div class="userpic userpic1" style="width: 42px; height: 42px;">
                            <div class="initials">AL</div>
                        </div>
                    </div>
                    <div class="body">
                        <div class="from_name">Alice Johnson</div>
                        <div class="text">
                            It's mixed data - numerical features with some categorical variables. 
                            I'm trying to predict customer behavior. The dataset has about 50k samples.
                        </div>
                        <div class="date" title="01.12.2023 10:22:45">Dec 1, 2023 at 10:22</div>
                    </div>
                </div>

                <!-- Message 4: Detailed technical advice -->
                <div class="message default clearfix">
                    <div class="pull_left userpic_wrap">
                        <div class="userpic userpic2" style="width: 42px; height: 42px;">
                            <div class="initials">BS</div>
                        </div>
                    </div>
                    <div class="body">
                        <div class="from_name">Bob Smith</div>
                        <div class="text">
                            Perfect! For that size and mixed data, I'd recommend:
                            1. RandomForestClassifier - handles mixed data well
                            2. Use preprocessing.LabelEncoder for categorical variables  
                            3. Try cross_validation with StratifiedKFold
                            4. Feature importance analysis with rf.feature_importances_
                            Let me know if you need code examples!
                        </div>
                        <div class="date" title="01.12.2023 10:25:12">Dec 1, 2023 at 10:25</div>
                    </div>
                </div>

                <!-- Message 5: Thank you and new participant -->
                <div class="message default clearfix">
                    <div class="pull_left userpic_wrap">
                        <div class="userpic userpic3" style="width: 42px; height: 42px;">
                            <div class="initials">CD</div>
                        </div>
                    </div>
                    <div class="body">
                        <div class="from_name">Carol Davis</div>
                        <div class="text">
                            Great discussion! I'd also suggest looking at XGBoost - 
                            it often outperforms RandomForest on structured data. 
                            The hyperparameter tuning is crucial though.
                        </div>
                        <div class="date" title="01.12.2023 10:30:18">Dec 1, 2023 at 10:30</div>
                    </div>
                </div>

                <!-- Message 6: Code sharing -->
                <div class="message default clearfix">
                    <div class="pull_left userpic_wrap">
                        <div class="userpic userpic1" style="width: 42px; height: 42px;">
                            <div class="initials">AL</div>
                        </div>
                    </div>
                    <div class="body">
                        <div class="from_name">Alice Johnson</div>
                        <div class="text">
                            Thanks everyone! This is really helpful. I'll try both approaches.
                            Should I use GridSearchCV for hyperparameter tuning?
                        </div>
                        <div class="date" title="01.12.2023 10:35:22">Dec 1, 2023 at 10:35</div>
                    </div>
                </div>
            </div>
        </div>
    </div>
</body>
</html>
        """
        
        # Create temporary file
        temp_file = tempfile.NamedTemporaryFile(mode='w', suffix='.html', delete=False, encoding='utf-8')
        temp_file.write(html_content)
        temp_file.close()
        
        return Path(temp_file.name)
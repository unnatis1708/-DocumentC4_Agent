## Purpose: Run a simple live check of the configured language model.
from app.llm_factory import get_llm

## Only call the model when this file is run as a script.
if __name__ == '__main__':
    language_model = get_llm()
    test_response = language_model.invoke('Reply with the word READY.')
    print(test_response.content)

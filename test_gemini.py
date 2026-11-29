from app.llm_factory import get_llm

if __name__ == '__main__':
    print(get_llm().invoke('Reply with the word READY.').content)

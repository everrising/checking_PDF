import os
from dotenv import load_dotenv

env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '.env')
load_dotenv(env_path, override=True)

class Config:
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev_secret_key_12345')
    
    OPENAI_API_KEY = os.getenv('OPENAI_API_KEY', '')
    OPENAI_MODEL = os.getenv('OPENAI_MODEL', 'gpt-4')
    
    DASHSCOPE_API_KEY = os.getenv('DASHSCOPE_API_KEY', '')
    DASHSCOPE_MODEL = os.getenv('DASHSCOPE_MODEL', 'qwen-plus')
    
    DEFAULT_LLM_PROVIDER = os.getenv('DEFAULT_LLM_PROVIDER', 'dashscope')
    
    UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'uploads')
    MAX_CONTENT_LENGTH = 50 * 1024 * 1024
    
    JOURNALS = {
        'cvpr': {
            'name': 'CVPR (Conference on Computer Vision and Pattern Recognition)',
            'format_url': 'https://cvpr.thecvf.com/Conferences/2025/AuthorGuidelines'
        },
        'iccv': {
            'name': 'ICCV (International Conference on Computer Vision)',
            'format_url': 'https://iccv2025.thecvf.com/call-for-papers/submission-guidelines/'
        },
        'neurips': {
            'name': 'NeurIPS (Conference on Neural Information Processing Systems)',
            'format_url': 'https://nips.cc/Conferences/2024/PaperInformation/AuthorResources'
        },
        'iclr': {
            'name': 'ICLR (International Conference on Learning Representations)',
            'format_url': 'https://iclr.cc/Conferences/2025/AuthorGuide'
        },
        'aaai': {
            'name': 'AAAI (Association for the Advancement of Artificial Intelligence)',
            'format_url': 'https://aaai.org/conference/aaai/aaai-25/call-for-papers/'
        }
    }
    
    @staticmethod
    def init_app(app):
        pass

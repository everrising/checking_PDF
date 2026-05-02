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
    CACHE_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'cache')
    RESULTS_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'results')
    
    MAX_CONTENT_LENGTH = 50 * 1024 * 1024
    
    JOURNALS = {
        'cvpr': {
            'name': 'CVPR - Conference on Computer Vision and Pattern Recognition',
            'format_url': 'https://cvpr.thecvf.com/Conferences/2025/AuthorGuidelines',
            'category': 'Computer Vision',
            'keywords': ['cvpr', 'computer vision', 'pattern recognition']
        },
        'iccv': {
            'name': 'ICCV - International Conference on Computer Vision',
            'format_url': 'https://iccv2025.thecvf.com/call-for-papers/submission-guidelines/',
            'category': 'Computer Vision',
            'keywords': ['iccv', 'computer vision']
        },
        'eccv': {
            'name': 'ECCV - European Conference on Computer Vision',
            'format_url': 'https://eccv.ecva.net/Conferences/2024/AuthorGuidelines',
            'category': 'Computer Vision',
            'keywords': ['eccv', 'computer vision']
        },
        'wacv': {
            'name': 'WACV - Winter Conference on Applications of Computer Vision',
            'format_url': 'https://wacv2025.thecvf.com/author-guidelines/',
            'category': 'Computer Vision',
            'keywords': ['wacv', 'computer vision']
        },
        'neurips': {
            'name': 'NeurIPS - Conference on Neural Information Processing Systems',
            'format_url': 'https://nips.cc/Conferences/2024/PaperInformation/AuthorResources',
            'category': 'Machine Learning',
            'keywords': ['neurips', 'nips', 'neural information processing']
        },
        'icml': {
            'name': 'ICML - International Conference on Machine Learning',
            'format_url': 'https://icml.cc/Conferences/2025/AuthorGuide',
            'category': 'Machine Learning',
            'keywords': ['icml', 'machine learning']
        },
        'iclr': {
            'name': 'ICLR - International Conference on Learning Representations',
            'format_url': 'https://iclr.cc/Conferences/2025/AuthorGuide',
            'category': 'Machine Learning',
            'keywords': ['iclr', 'learning representations']
        },
        'kdd': {
            'name': 'KDD - ACM SIGKDD Conference on Knowledge Discovery and Data Mining',
            'format_url': 'https://kdd2025.kdd.org/call-for-papers/',
            'category': 'Data Mining',
            'keywords': ['kdd', 'knowledge discovery', 'data mining']
        },
        'aaai': {
            'name': 'AAAI - Association for the Advancement of Artificial Intelligence',
            'format_url': 'https://aaai.org/conference/aaai/aaai-25/call-for-papers/',
            'category': 'Artificial Intelligence',
            'keywords': ['aaai', 'artificial intelligence']
        },
        'ijcai': {
            'name': 'IJCAI - International Joint Conference on Artificial Intelligence',
            'format_url': 'https://ijcai25.org/calls/',
            'category': 'Artificial Intelligence',
            'keywords': ['ijcai', 'artificial intelligence']
        },
        'aistats': {
            'name': 'AISTATS - International Conference on Artificial Intelligence and Statistics',
            'format_url': 'https://aistats.org/aistats2025/authorinfo.html',
            'category': 'Machine Learning',
            'keywords': ['aistats', 'statistics', 'machine learning']
        },
        'acl': {
            'name': 'ACL - Annual Meeting of the Association for Computational Linguistics',
            'format_url': 'https://2025.aclweb.org/calls/papers/',
            'category': 'Natural Language Processing',
            'keywords': ['acl', 'computational linguistics', 'nlp']
        },
        'emnlp': {
            'name': 'EMNLP - Conference on Empirical Methods in Natural Language Processing',
            'format_url': 'https://2024.emnlp.org/calls/papers/',
            'category': 'Natural Language Processing',
            'keywords': ['emnlp', 'empirical methods', 'nlp']
        },
        'naacl': {
            'name': 'NAACL - North American Chapter of the Association for Computational Linguistics',
            'format_url': 'https://2025.naacl.org/calls/papers/',
            'category': 'Natural Language Processing',
            'keywords': ['naacl', 'computational linguistics', 'nlp']
        },
        'coling': {
            'name': 'COLING - International Conference on Computational Linguistics',
            'format_url': 'https://lrec-coling-2024.org/calls/',
            'category': 'Natural Language Processing',
            'keywords': ['coling', 'computational linguistics', 'lrec']
        },
        'sigir': {
            'name': 'SIGIR - ACM SIGIR Conference on Research and Development in Information Retrieval',
            'format_url': 'https://sigir.org/sigir2025/call-for-papers/',
            'category': 'Information Retrieval',
            'keywords': ['sigir', 'information retrieval']
        },
        'www': {
            'name': 'The Web Conference (WWW)',
            'format_url': 'https://www2025.thewebconf.org/calls/',
            'category': 'Web Technologies',
            'keywords': ['www', 'web conference', 'the web conf']
        },
        'sigmod': {
            'name': 'SIGMOD - ACM SIGMOD International Conference on Management of Data',
            'format_url': 'https://2025.sigmod.org/calls.html',
            'category': 'Database',
            'keywords': ['sigmod', 'data management', 'database']
        },
        'vldb': {
            'name': 'VLDB - Very Large Data Bases Endowment Conference',
            'format_url': 'https://vldb.org/2025/',
            'category': 'Database',
            'keywords': ['vldb', 'very large data bases', 'database']
        },
        'icde': {
            'name': 'ICDE - IEEE International Conference on Data Engineering',
            'format_url': 'https://ieee-icde.org/2025/calls/',
            'category': 'Database',
            'keywords': ['icde', 'data engineering', 'database']
        },
        'pami': {
            'name': 'IEEE TPAMI - Transactions on Pattern Analysis and Machine Intelligence',
            'format_url': 'https://www.computer.org/csdl/journal/tp',
            'category': 'Journal',
            'keywords': ['pami', 'pattern analysis', 'machine intelligence']
        },
        'tip': {
            'name': 'IEEE TIP - Transactions on Image Processing',
            'format_url': 'https://www.signalprocessingsociety.org/publications/periodicals/image-processing/',
            'category': 'Journal',
            'keywords': ['tip', 'image processing']
        },
        'tnnls': {
            'name': 'IEEE TNNLS - Transactions on Neural Networks and Learning Systems',
            'format_url': 'https://cis.ieee.org/publications/t-neural-networks-and-learning-systems',
            'category': 'Journal',
            'keywords': ['tnnls', 'neural networks', 'learning systems']
        },
        'tacl': {
            'name': 'TACL - Transactions of the Association for Computational Linguistics',
            'format_url': 'https://transacl.org/index.php/tacl/about',
            'category': 'Journal',
            'keywords': ['tacl', 'computational linguistics']
        },
        'nmi': {
            'name': 'Nature Machine Intelligence',
            'format_url': 'https://www.nature.com/natmachintell/authors-and-referees',
            'category': 'Journal',
            'keywords': ['nmi', 'nature machine intelligence']
        },
        'ncomms': {
            'name': 'Nature Communications',
            'format_url': 'https://www.nature.com/ncomms/authors-and-referees',
            'category': 'Journal',
            'keywords': ['nature communications']
        },
        'pr': {
            'name': 'Pattern Recognition',
            'format_url': 'https://www.sciencedirect.com/journal/pattern-recognition',
            'category': 'Journal',
            'keywords': ['pattern recognition']
        },
        'nn': {
            'name': 'Neural Networks',
            'format_url': 'https://www.sciencedirect.com/journal/neural-networks',
            'category': 'Journal',
            'keywords': ['neural networks']
        },
        'aij': {
            'name': 'Artificial Intelligence Journal',
            'format_url': 'https://www.sciencedirect.com/journal/artificial-intelligence',
            'category': 'Journal',
            'keywords': ['artificial intelligence journal']
        },
        'jacm': {
            'name': 'JACM - Journal of the ACM',
            'format_url': 'https://dl.acm.org/journal/jacm',
            'category': 'Journal',
            'keywords': ['jacm', 'journal of the acm']
        },
    }
    
    @staticmethod
    def init_app(app):
        os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
        os.makedirs(app.config['CACHE_FOLDER'], exist_ok=True)
        os.makedirs(app.config['RESULTS_FOLDER'], exist_ok=True)

import os
import uuid
from flask import Flask, render_template, request, jsonify, redirect, url_for, session
from werkzeug.utils import secure_filename
from config import Config
from pdf_processor import PDFProcessor
from web_scraper import WebScraper
from llm_integration import LLMFactory

app = Flask(__name__)
app.config.from_object(Config)
Config.init_app(app)

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in {'pdf'}

@app.route('/')
def index():
    journals = app.config['JOURNALS']
    llm_providers = LLMFactory.list_providers()
    return render_template('index.html', journals=journals, llm_providers=llm_providers)

@app.route('/upload', methods=['POST'])
def upload_file():
    if 'pdf_file' not in request.files:
        return jsonify({'error': 'No file part'}), 400
    
    file = request.files['pdf_file']
    journal = request.form.get('journal', '')
    custom_format_url = request.form.get('custom_format_url', '')
    llm_provider = request.form.get('llm_provider', app.config['DEFAULT_LLM_PROVIDER'])
    
    if file.filename == '':
        return jsonify({'error': 'No selected file'}), 400
    
    if not file or not allowed_file(file.filename):
        return jsonify({'error': 'Invalid file type. Please upload a PDF file.'}), 400
    
    if not journal and not custom_format_url:
        return jsonify({'error': 'Please select a journal or provide a custom format URL'}), 400
    
    filename = secure_filename(file.filename)
    unique_filename = f"{uuid.uuid4()}_{filename}"
    file_path = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)
    file.save(file_path)
    
    try:
        format_url = custom_format_url if custom_format_url else app.config['JOURNALS'][journal]['format_url']
        journal_name = custom_format_url if custom_format_url else app.config['JOURNALS'][journal]['name']
        
        analysis_results = process_paper(file_path, format_url, journal_name, llm_provider)
        
        session['analysis_results'] = analysis_results
        session['journal_name'] = journal_name
        session['file_name'] = filename
        
        return redirect(url_for('results'))
        
    except Exception as e:
        if os.path.exists(file_path):
            os.remove(file_path)
        return jsonify({'error': str(e)}), 500

@app.route('/results')
def results():
    analysis_results = session.get('analysis_results')
    journal_name = session.get('journal_name')
    file_name = session.get('file_name')
    
    if not analysis_results:
        return redirect(url_for('index'))
    
    return render_template('results.html', 
                         results=analysis_results,
                         journal_name=journal_name,
                         file_name=file_name)

def process_paper(pdf_path: str, format_url: str, journal_name: str, llm_provider: str) -> dict:
    print(f"Processing paper: {pdf_path}")
    print(f"Journal: {journal_name}")
    print(f"Format URL: {format_url}")
    print(f"LLM Provider: {llm_provider}")
    
    print("\n1. Analyzing PDF structure...")
    with PDFProcessor(pdf_path) as processor:
        pdf_analysis = processor.get_full_analysis()
        print(f"   - Page count: {pdf_analysis['page_count']}")
        print(f"   - Images found: {len(pdf_analysis['images_info'])}")
        print(f"   - Tables found: {len(pdf_analysis['tables_info'])}")
    
    print("\n2. Scraping format requirements...")
    with WebScraper(delay=1.0) as scraper:
        format_data = scraper.scrape_journal_format_requirements(format_url, max_depth=2)
        format_requirements = format_data['content']
        print(f"   - Pages scraped: {format_data['pages_scraped']}")
        print(f"   - Content length: {len(format_requirements)} characters")
    
    print("\n3. Analyzing format with LLM...")
    if llm_provider == 'openai':
        api_key = app.config['OPENAI_API_KEY']
        model = app.config['OPENAI_MODEL']
        if not api_key:
            raise ValueError("OpenAI API key not configured. Please set OPENAI_API_KEY in .env file.")
        
        llm = LLMFactory.create('openai', api_key=api_key, model=model)
        
    elif llm_provider == 'dashscope':
        api_key = app.config['DASHSCOPE_API_KEY']
        model = app.config['DASHSCOPE_MODEL']
        if not api_key:
            raise ValueError("DashScope API key not configured. Please set DASHSCOPE_API_KEY in .env file.")
        
        llm = LLMFactory.create('dashscope', api_key=api_key, model=model)
    else:
        raise ValueError(f"Unsupported LLM provider: {llm_provider}")
    
    analysis_result = llm.analyze_paper_format(format_requirements, pdf_analysis)
    
    result = {
        'journal_name': journal_name,
        'format_url': format_url,
        'pdf_info': {
            'page_count': pdf_analysis['page_count'],
            'document_info': pdf_analysis['document_info'],
            'images_count': len(pdf_analysis['images_info']),
            'tables_count': len(pdf_analysis['tables_info'])
        },
        'format_requirements_summary': {
            'pages_scraped': format_data['pages_scraped'],
            'content_length': len(format_requirements)
        },
        'llm_analysis': analysis_result
    }
    
    if os.path.exists(pdf_path):
        os.remove(pdf_path)
    
    return result

@app.route('/api/analyze', methods=['POST'])
def api_analyze():
    if 'pdf_file' not in request.files:
        return jsonify({'error': 'No file part'}), 400
    
    file = request.files['pdf_file']
    journal = request.form.get('journal', '')
    custom_format_url = request.form.get('custom_format_url', '')
    llm_provider = request.form.get('llm_provider', app.config['DEFAULT_LLM_PROVIDER'])
    
    if file.filename == '':
        return jsonify({'error': 'No selected file'}), 400
    
    if not file or not allowed_file(file.filename):
        return jsonify({'error': 'Invalid file type. Please upload a PDF file.'}), 400
    
    if not journal and not custom_format_url:
        return jsonify({'error': 'Please select a journal or provide a custom format URL'}), 400
    
    filename = secure_filename(file.filename)
    unique_filename = f"{uuid.uuid4()}_{filename}"
    file_path = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)
    file.save(file_path)
    
    try:
        format_url = custom_format_url if custom_format_url else app.config['JOURNALS'][journal]['format_url']
        journal_name = custom_format_url if custom_format_url else app.config['JOURNALS'][journal]['name']
        
        analysis_results = process_paper(file_path, format_url, journal_name, llm_provider)
        
        return jsonify(analysis_results)
        
    except Exception as e:
        if os.path.exists(file_path):
            os.remove(file_path)
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)

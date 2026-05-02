import os
import uuid
import json
from typing import Optional
from flask import Flask, render_template, request, jsonify, redirect, url_for, session, flash
from werkzeug.utils import secure_filename
from config import Config
from pdf_processor import PDFProcessor
from web_scraper import WebScraper
from llm_integration import LLMFactory

app = Flask(__name__)
app.config.from_object(Config)
Config.init_app(app)

RESULTS_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'results')
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(RESULTS_FOLDER, exist_ok=True)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in {'pdf'}

def save_results_to_file(results: dict) -> str:
    result_id = str(uuid.uuid4())
    result_path = os.path.join(RESULTS_FOLDER, f'{result_id}.json')
    with open(result_path, 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    return result_id

def load_results_from_file(result_id: str) -> Optional[dict]:
    result_path = os.path.join(RESULTS_FOLDER, f'{result_id}.json')
    if os.path.exists(result_path):
        with open(result_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    return None

@app.route('/')
def index():
    journals = app.config['JOURNALS']
    llm_providers = LLMFactory.list_providers()
    return render_template('index.html', journals=journals, llm_providers=llm_providers)

@app.route('/upload', methods=['POST'])
def upload_file():
    if 'pdf_file' not in request.files:
        return jsonify({'success': False, 'error': '没有选择文件', 'error_type': 'file_error'}), 400
    
    file = request.files['pdf_file']
    journal = request.form.get('journal', '')
    custom_format_url = request.form.get('custom_format_url', '')
    llm_provider = request.form.get('llm_provider', app.config['DEFAULT_LLM_PROVIDER'])
    
    if file.filename == '':
        return jsonify({'success': False, 'error': '没有选择文件', 'error_type': 'file_error'}), 400
    
    if not file or not allowed_file(file.filename):
        return jsonify({'success': False, 'error': '文件格式错误，请上传PDF文件', 'error_type': 'file_error'}), 400
    
    if not journal and not custom_format_url:
        return jsonify({'success': False, 'error': '请选择期刊/会议或输入自定义格式要求URL', 'error_type': 'input_error'}), 400
    
    filename = secure_filename(file.filename)
    unique_filename = f"{uuid.uuid4()}_{filename}"
    file_path = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)
    file.save(file_path)
    
    try:
        format_url = custom_format_url if custom_format_url else app.config['JOURNALS'][journal]['format_url']
        journal_name = custom_format_url if custom_format_url else app.config['JOURNALS'][journal]['name']
        
        analysis_results = process_paper(file_path, format_url, journal_name, llm_provider)
        
        if analysis_results.get('error'):
            error_type = analysis_results.get('error_type', 'unknown_error')
            return jsonify({
                'success': False, 
                'error': analysis_results['error'], 
                'error_type': error_type,
                'details': analysis_results.get('details', {})
            }), 400
        
        result_id = save_results_to_file(analysis_results)
        
        return jsonify({
            'success': True, 
            'result_id': result_id,
            'redirect_url': url_for('results', result_id=result_id)
        })
        
    except Exception as e:
        if os.path.exists(file_path):
            os.remove(file_path)
        return jsonify({
            'success': False, 
            'error': str(e), 
            'error_type': 'exception'
        }), 500

@app.route('/results/<result_id>')
def results(result_id):
    analysis_results = load_results_from_file(result_id)
    
    if not analysis_results:
        flash('分析结果已过期或不存在，请重新上传', 'error')
        return redirect(url_for('index'))
    
    return render_template('results.html', 
                         results=analysis_results,
                         journal_name=analysis_results.get('journal_name', '未知'),
                         file_name=analysis_results.get('file_name', '未知'),
                         result_id=result_id)

def process_paper(pdf_path: str, format_url: str, journal_name: str, llm_provider: str) -> dict:
    print(f"Processing paper: {pdf_path}")
    print(f"Journal: {journal_name}")
    print(f"Format URL: {format_url}")
    print(f"LLM Provider: {llm_provider}")
    
    if llm_provider == 'openai':
        llm_api_key = app.config['OPENAI_API_KEY']
        llm_model = app.config['OPENAI_MODEL']
    elif llm_provider == 'dashscope':
        llm_api_key = app.config['DASHSCOPE_API_KEY']
        llm_model = app.config['DASHSCOPE_MODEL']
    else:
        llm_api_key = None
        llm_model = None
    
    print("\n1. Analyzing PDF structure...")
    try:
        with PDFProcessor(pdf_path) as processor:
            pdf_analysis = processor.get_full_analysis()
            print(f"   - Page count: {pdf_analysis['page_count']}")
            print(f"   - Images found: {len(pdf_analysis['images_info'])}")
            print(f"   - Tables found: {len(pdf_analysis['tables_info'])}")
    except Exception as e:
        return {
            'error': f'PDF解析失败: {str(e)}',
            'error_type': 'pdf_error',
            'details': {'message': '无法解析PDF文件，请确保文件未损坏'}
        }
    
    print("\n2. Scraping format requirements...")
    try:
        with WebScraper(
            delay=1.0, 
            cache_dir=app.config['CACHE_FOLDER'],
            llm_provider=llm_provider,
            llm_api_key=llm_api_key,
            llm_model=llm_model,
            use_llm_classification=True
        ) as scraper:
            format_data = scraper.scrape_journal_format_requirements(format_url, max_depth=3, max_pages=15)
            format_requirements = format_data['content']
            pages_scraped = format_data['pages_scraped']
            content_length = len(format_requirements)
            
            print(f"   - Pages scraped: {pages_scraped}")
            print(f"   - Content length: {content_length} characters")
            print(f"   - Success: {format_data.get('success', False)}")
            
            if not format_data.get('success', False):
                total_relevance = format_data.get('total_relevance', 0)
                relevant_pages = format_data.get('relevant_pages', 0)
                
                if pages_scraped == 0:
                    error_msg = f'无法爬取格式要求页面，请检查URL是否正确'
                    detail_msg = '无法访问目标页面，可能是网络问题或URL错误'
                elif relevant_pages == 0:
                    error_msg = f'爬取到的页面中未找到格式要求相关内容'
                    detail_msg = '已访问页面，但未发现格式要求相关信息，请确认URL指向正确的作者指南页面'
                elif total_relevance < 20.0:
                    error_msg = f'爬取到的格式要求内容相关性较低，无法进行有效分析'
                    detail_msg = '页面内容可能不包含格式要求，或者需要登录才能访问'
                else:
                    error_msg = f'爬取失败，无法获取有效的格式要求内容'
                    detail_msg = '未知错误，请尝试使用其他URL或手动检查期刊官网'
                
                return {
                    'error': error_msg,
                    'error_type': 'scrape_error',
                    'details': {
                        'url': format_url,
                        'pages_scraped': pages_scraped,
                        'relevant_pages': relevant_pages,
                        'total_relevance': round(total_relevance, 1),
                        'content_length': content_length,
                        'message': detail_msg
                    }
                }
    except Exception as e:
        return {
            'error': f'爬取格式要求失败: {str(e)}',
            'error_type': 'scrape_error',
            'details': {
                'url': format_url,
                'message': '网络错误或无法访问目标网站'
            }
        }
    
    print("\n3. Analyzing format with LLM...")
    try:
        if llm_provider == 'openai':
            api_key = app.config['OPENAI_API_KEY']
            model = app.config['OPENAI_MODEL']
            if not api_key:
                return {
                    'error': 'OpenAI API密钥未配置，请在.env文件中设置OPENAI_API_KEY',
                    'error_type': 'llm_config_error',
                    'details': {'message': '缺少API密钥'}
                }
            
            llm = LLMFactory.create('openai', api_key=api_key, model=model)
            
        elif llm_provider == 'dashscope':
            api_key = app.config['DASHSCOPE_API_KEY']
            model = app.config['DASHSCOPE_MODEL']
            if not api_key:
                return {
                    'error': '阿里云通义千问API密钥未配置，请在.env文件中设置DASHSCOPE_API_KEY',
                    'error_type': 'llm_config_error',
                    'details': {'message': '缺少API密钥'}
                }
            
            llm = LLMFactory.create('dashscope', api_key=api_key, model=model)
        else:
            return {
                'error': f'不支持的大模型提供商: {llm_provider}',
                'error_type': 'llm_config_error',
                'details': {'message': '请选择有效的大模型提供商'}
            }
        
        enhanced_format_requirements = (
            f"【来源期刊】: {journal_name}\n"
            f"【格式要求URL】: {format_url}\n"
            f"【爬取页面数】: {pages_scraped}\n"
            f"【以下是具体格式要求内容】:\n"
            f"{format_requirements}"
        )
        
        analysis_result = llm.analyze_paper_format(enhanced_format_requirements, pdf_analysis)
        
        raw_response = analysis_result.get('raw_response', '')
        if raw_response and '解析失败' in analysis_result.get('overall_assessment', ''):
            print("LLM响应解析失败，尝试提取关键信息...")
            analysis_result = {
                'overall_assessment': analysis_result.get('overall_assessment', '分析完成'),
                'issues': analysis_result.get('issues', []),
                'missing_elements': analysis_result.get('missing_elements', []),
                'recommendations': analysis_result.get('recommendations', []),
                'raw_response': raw_response[:5000] if len(raw_response) > 5000 else raw_response
            }
        
        result = {
            'journal_name': journal_name,
            'format_url': format_url,
            'file_name': os.path.basename(pdf_path).split('_', 1)[1] if '_' in os.path.basename(pdf_path) else os.path.basename(pdf_path),
            'pdf_info': {
                'page_count': pdf_analysis['page_count'],
                'document_info': pdf_analysis['document_info'],
                'images_count': len(pdf_analysis['images_info']),
                'tables_count': len(pdf_analysis['tables_info'])
            },
            'format_requirements_summary': {
                'pages_scraped': pages_scraped,
                'content_length': content_length,
                'url': format_url,
                'journal_name': journal_name
            },
            'llm_analysis': analysis_result
        }
        
    except Exception as e:
        error_msg = str(e)
        if 'API' in error_msg or 'api' in error_msg or 'key' in error_msg:
            return {
                'error': f'大模型API调用失败: {error_msg}',
                'error_type': 'llm_api_error',
                'details': {
                    'provider': llm_provider,
                    'message': '请检查API密钥是否正确，以及账户是否有足够的额度'
                }
            }
        else:
            return {
                'error': f'大模型分析失败: {error_msg}',
                'error_type': 'llm_error',
                'details': {
                    'provider': llm_provider,
                    'message': '分析过程中出现错误'
                }
            }
    
    if os.path.exists(pdf_path):
        os.remove(pdf_path)
    
    return result

@app.route('/api/analyze', methods=['POST'])
def api_analyze():
    if 'pdf_file' not in request.files:
        return jsonify({'success': False, 'error': 'No file part'}), 400
    
    file = request.files['pdf_file']
    journal = request.form.get('journal', '')
    custom_format_url = request.form.get('custom_format_url', '')
    llm_provider = request.form.get('llm_provider', app.config['DEFAULT_LLM_PROVIDER'])
    
    if file.filename == '':
        return jsonify({'success': False, 'error': 'No selected file'}), 400
    
    if not file or not allowed_file(file.filename):
        return jsonify({'success': False, 'error': 'Invalid file type. Please upload a PDF file.'}), 400
    
    if not journal and not custom_format_url:
        return jsonify({'success': False, 'error': 'Please select a journal or provide a custom format URL'}), 400
    
    filename = secure_filename(file.filename)
    unique_filename = f"{uuid.uuid4()}_{filename}"
    file_path = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)
    file.save(file_path)
    
    try:
        format_url = custom_format_url if custom_format_url else app.config['JOURNALS'][journal]['format_url']
        journal_name = custom_format_url if custom_format_url else app.config['JOURNALS'][journal]['name']
        
        analysis_results = process_paper(file_path, format_url, journal_name, llm_provider)
        
        if analysis_results.get('error'):
            return jsonify({
                'success': False, 
                'error': analysis_results['error'],
                'details': analysis_results.get('details', {})
            }), 400
        
        return jsonify({'success': True, 'data': analysis_results})
        
    except Exception as e:
        if os.path.exists(file_path):
            os.remove(file_path)
        return jsonify({'success': False, 'error': str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)

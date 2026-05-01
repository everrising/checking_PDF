import os
import pdfplumber
from pypdf import PdfReader
from typing import Dict, List, Any, Optional
import io

class PDFProcessor:
    def __init__(self, pdf_path: str):
        self.pdf_path = pdf_path
        self.reader = PdfReader(pdf_path)
        self.plumber = pdfplumber.open(pdf_path)
        
    def get_page_count(self) -> int:
        return len(self.reader.pages)
    
    def extract_text(self) -> str:
        all_text = []
        for page in self.plumber.pages:
            text = page.extract_text()
            if text:
                all_text.append(f"--- Page {page.page_number} ---\n{text}")
        return "\n\n".join(all_text)
    
    def extract_layout_info(self) -> List[Dict[str, Any]]:
        layout_info = []
        for i, page in enumerate(self.plumber.pages):
            page_info = {
                'page_number': i + 1,
                'width': page.width,
                'height': page.height,
                'lines': []
            }
            
            lines = page.extract_lines()
            for line in lines:
                line_info = {
                    'text': line.get('text', ''),
                    'x0': line.get('x0', 0),
                    'y0': line.get('y0', 0),
                    'x1': line.get('x1', 0),
                    'y1': line.get('y1', 0),
                    'font_name': line.get('fontname', ''),
                    'font_size': line.get('size', 0),
                }
                page_info['lines'].append(line_info)
            
            layout_info.append(page_info)
        
        return layout_info
    
    def extract_font_info(self) -> List[Dict[str, Any]]:
        font_info = []
        for i, page in enumerate(self.plumber.pages):
            chars = page.chars
            fonts_on_page = {}
            
            for char in chars:
                font_name = char.get('fontname', 'Unknown')
                font_size = char.get('size', 0)
                
                key = (font_name, font_size)
                if key not in fonts_on_page:
                    fonts_on_page[key] = {
                        'font_name': font_name,
                        'font_size': font_size,
                        'count': 0,
                        'page_number': i + 1
                    }
                fonts_on_page[key]['count'] += 1
            
            font_info.extend(list(fonts_on_page.values()))
        
        return font_info
    
    def extract_images(self) -> List[Dict[str, Any]]:
        images_info = []
        for i, page in enumerate(self.plumber.pages):
            images = page.images
            for img in images:
                img_info = {
                    'page_number': i + 1,
                    'x0': img.get('x0', 0),
                    'y0': img.get('y0', 0),
                    'x1': img.get('x1', 0),
                    'y1': img.get('y1', 0),
                    'width': img.get('width', 0),
                    'height': img.get('height', 0)
                }
                images_info.append(img_info)
        
        return images_info
    
    def extract_tables(self) -> List[Dict[str, Any]]:
        tables_info = []
        for i, page in enumerate(self.plumber.pages):
            tables = page.extract_tables()
            for table_idx, table in enumerate(tables):
                if table:
                    table_info = {
                        'page_number': i + 1,
                        'table_index': table_idx,
                        'row_count': len(table),
                        'col_count': len(table[0]) if table else 0,
                        'content': table
                    }
                    tables_info.append(table_info)
        
        return tables_info
    
    def get_document_info(self) -> Dict[str, Any]:
        info = self.reader.metadata
        return {
            'title': info.get('/Title', ''),
            'author': info.get('/Author', ''),
            'subject': info.get('/Subject', ''),
            'creator': info.get('/Creator', ''),
            'producer': info.get('/Producer', ''),
            'creation_date': info.get('/CreationDate', ''),
            'modification_date': info.get('/ModDate', ''),
            'page_count': self.get_page_count()
        }
    
    def get_full_analysis(self) -> Dict[str, Any]:
        return {
            'document_info': self.get_document_info(),
            'page_count': self.get_page_count(),
            'text': self.extract_text(),
            'layout_info': self.extract_layout_info(),
            'font_info': self.extract_font_info(),
            'images_info': self.extract_images(),
            'tables_info': self.extract_tables()
        }
    
    def close(self):
        self.plumber.close()
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

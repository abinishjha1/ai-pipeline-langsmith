"""PDF processor for loading and chunking PDF documents."""

from typing import List
from pathlib import Path
from pypdf import PdfReader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document

from src.config import Config


class PDFProcessor:
    """Handles PDF loading and text chunking for RAG pipeline."""
    
    def __init__(
        self, 
        chunk_size: int = None, 
        chunk_overlap: int = None
    ):
        """
        Initialize the PDF processor.
        
        Args:
            chunk_size: Size of text chunks (default from Config)
            chunk_overlap: Overlap between chunks (default from Config)
        """
        self.chunk_size = chunk_size or Config.CHUNK_SIZE
        self.chunk_overlap = chunk_overlap or Config.CHUNK_OVERLAP
        
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap,
            length_function=len,
            separators=["\n\n", "\n", " ", ""],
        )
    
    def load_pdf(self, file_path: str) -> List[Document]:
        """
        Load a PDF file and return its contents as documents.
        
        Args:
            file_path: Path to the PDF file
            
        Returns:
            List of Document objects with page content and metadata
            
        Raises:
            FileNotFoundError: If the PDF file doesn't exist
            ValueError: If the file is not a PDF
        """
        path = Path(file_path)
        
        if not path.exists():
            raise FileNotFoundError(f"PDF file not found: {file_path}")
        
        if path.suffix.lower() != ".pdf":
            raise ValueError(f"File is not a PDF: {file_path}")
        
        with path.open("rb") as stream:
            return self._read_pages(stream, path.name)

    @staticmethod
    def _read_pages(stream, filename):
        pdf = PdfReader(stream)
        if len(pdf.pages) > 250:
            raise ValueError("Limit PDFs to 250 pages.")
        return [Document(page_content=page.extract_text() or "",
                         metadata={"source_file": filename, "page": number})
                for number, page in enumerate(pdf.pages, 1)]
    
    def load_pdf_from_bytes(self, file_bytes: bytes, filename: str) -> List[Document]:
        """
        Load a PDF from bytes (useful for Streamlit file uploads).
        
        Args:
            file_bytes: PDF file content as bytes
            filename: Original filename for metadata
            
        Returns:
            List of Document objects
        """
        from io import BytesIO
        return self._read_pages(BytesIO(file_bytes), filename)
    
    def chunk_documents(self, documents: List[Document]) -> List[Document]:
        """
        Split documents into smaller chunks for embedding.
        
        Args:
            documents: List of Document objects to chunk
            
        Returns:
            List of chunked Document objects with preserved metadata
        """
        if not documents:
            return []
        
        chunks = self.text_splitter.split_documents(documents)
        
        # Add chunk index to metadata
        for i, chunk in enumerate(chunks):
            chunk.metadata["chunk_index"] = i
        
        return chunks
    
    def process_pdf(self, file_path: str) -> List[Document]:
        """
        Load and chunk a PDF file in one step.
        
        Args:
            file_path: Path to the PDF file
            
        Returns:
            List of chunked Document objects ready for embedding
        """
        documents = self.load_pdf(file_path)
        return self.chunk_documents(documents)
    
    def process_pdf_bytes(self, file_bytes: bytes, filename: str) -> List[Document]:
        """
        Load and chunk PDF from bytes in one step.
        
        Args:
            file_bytes: PDF file content as bytes
            filename: Original filename for metadata
            
        Returns:
            List of chunked Document objects ready for embedding
        """
        documents = self.load_pdf_from_bytes(file_bytes, filename)
        return self.chunk_documents(documents)

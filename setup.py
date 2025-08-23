"""
Setup script for Finnish Learning Game Backend.
Initializes the environment and prepares the application for running.
"""

import os
import sys
import subprocess
import platform
from pathlib import Path


class BackendSetup:
    """Handles the backend setup process."""
    
    def __init__(self):
        """Initialize setup configuration."""
        self.root_dir = Path(__file__).parent
        self.venv_dir = self.root_dir / "venv"
        self.requirements_file = self.root_dir / "requirements.txt"
        self.env_file = self.root_dir / ".env"
        self.env_example_file = self.root_dir / ".env.example"
        
        # Note: API keys should be provided via environment variables or .env file
        # These are placeholder values for demonstration only
        self.supabase_url = "your_supabase_url_here"
        self.supabase_key = "your_supabase_anon_key_here"
        self.gemini_api_key = "your_gemini_api_key_here"
    
    def create_virtual_environment(self):
        """Create a Python virtual environment."""
        print("Creating virtual environment...")
        
        if self.venv_dir.exists():
            print(f"Virtual environment already exists at {self.venv_dir}")
            return
        
        subprocess.run([sys.executable, "-m", "venv", str(self.venv_dir)], check=True)
        print("Virtual environment created successfully")
    
    def get_pip_command(self):
        """Get the appropriate pip command for the platform."""
        if platform.system() == "Windows":
            return str(self.venv_dir / "Scripts" / "pip.exe")
        else:
            return str(self.venv_dir / "bin" / "pip")
    
    def get_python_command(self):
        """Get the appropriate python command for the platform."""
        if platform.system() == "Windows":
            return str(self.venv_dir / "Scripts" / "python.exe")
        else:
            return str(self.venv_dir / "bin" / "python")
    
    def install_dependencies(self):
        """Install Python dependencies."""
        print("Installing dependencies...")
        
        pip_cmd = self.get_pip_command()
        python_cmd = self.get_python_command()
        
        # Upgrade pip first using python -m pip
        try:
            subprocess.run([python_cmd, "-m", "pip", "install", "--upgrade", "pip"], check=True)
        except subprocess.CalledProcessError:
            print("Warning: Could not upgrade pip, continuing with current version...")
        
        # Install requirements
        if self.requirements_file.exists():
            subprocess.run([pip_cmd, "install", "-r", str(self.requirements_file)], check=True)
            print("Dependencies installed successfully")
        else:
            print(f"Error: {self.requirements_file} not found")
            sys.exit(1)
    
    def create_env_file(self):
        """Create .env file with necessary configuration."""
        print("Creating .env file...")
        
        if self.env_file.exists():
            print(".env file already exists. Skipping...")
            return
        
        env_content = """# Supabase Configuration
SUPABASE_URL=your_supabase_url_here
SUPABASE_KEY=your_supabase_anon_key_here

# Gemini API Configuration
GEMINI_API_KEY=your_gemini_api_key_here

# Application Configuration
APP_NAME=Finnish Learning Game Backend
APP_VERSION=1.0.0
DEBUG=True
HOST=0.0.0.0
PORT=8000
"""
        
        self.env_file.write_text(env_content)
        print(".env file created successfully")
        print("⚠️  IMPORTANT: Please update the .env file with your actual API keys!")
        print("   - Get Supabase keys from: https://supabase.com/dashboard/project/[your-project]/settings/api")
        print("   - Get Gemini API key from: https://makersuite.google.com/app/apikey")
    
    def print_instructions(self):
        """Print instructions for running the application."""
        python_cmd = self.get_python_command()
        
        print("\n" + "="*60)
        print("Setup completed successfully!")
        print("="*60)
        print("\nTo run the application:")
        print(f"\n1. Activate the virtual environment:")
        
        if platform.system() == "Windows":
            print(f"   {self.venv_dir}\\Scripts\\activate")
        else:
            print(f"   source {self.venv_dir}/bin/activate")
        
        print(f"\n2. Run the application:")
        print(f"   {python_cmd} -m uvicorn app.main:app --reload")
        print(f"\n   Or simply:")
        print(f"   {python_cmd} app/main.py")
        
        print(f"\n3. Access the API documentation:")
        print(f"   http://localhost:8000/docs")
        
        print(f"\n4. Test the login endpoint:")
        print(f"   POST http://localhost:8000/api/v1/auth/login")
        print(f"   Body: {{}} (for new user) or {{\"login_id\": \"existing_id\"}}")
        
        print("\n" + "="*60)
        print("\nIMPORTANT SECURITY NOTES:")
        print("1. The API keys in this setup are exposed. In production:")
        print("   - Use environment variables or secrets management")
        print("   - Never commit API keys to version control")
        print("   - Rotate the keys regularly")
        print("2. Enable Row Level Security (RLS) in Supabase for production")
        print("3. Configure proper CORS origins for your Unity application")
        print("="*60 + "\n")
    
    def run(self):
        """Run the complete setup process."""
        print("Starting Finnish Learning Game Backend Setup...")
        print("="*60)
        
        try:
            # Change to script directory
            os.chdir(self.root_dir)
            
            # Run setup steps
            self.create_virtual_environment()
            self.install_dependencies()
            self.create_env_file()
            self.print_instructions()
            
        except subprocess.CalledProcessError as e:
            print(f"\nError during setup: {e}")
            sys.exit(1)
        except Exception as e:
            print(f"\nUnexpected error: {e}")
            sys.exit(1)


if __name__ == "__main__":
    setup = BackendSetup()
    setup.run()

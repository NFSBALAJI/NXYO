from setuptools import setup, find_packages

with open("requirements.txt", "r") as fh:
    requirements = fh.read().splitlines()

setup(
    name="nyxo-backend",
    version="1.0.1",
    author="Nyxo Team",
    description="Nyxo Backend - Law Firm KPI Analytics",
    long_description_content_type="text/markdown",
    packages=find_packages(),
    install_requires=requirements,
    python_requires=">=3.8",
    classifiers=[
        "Programming Language :: Python :: 3",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
    ],
    entry_points={
        'console_scripts': [
            'nyxo-backend=api.main:main',
        ],
    },
    include_package_data=True,
    package_data={
        'backend': ['*.json', '*.py'],
        'api': ['*.py'],
    },
)

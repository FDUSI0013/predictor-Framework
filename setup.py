from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

with open("requirements.txt", "r", encoding="utf-8") as fh:
    requirements = [line.strip() for line in fh if line.strip() and not line.startswith("#")]

setup(
    name="process-failure-predictor",
    version="1.0.0",
    author="Process Mining Team",
    description="Production-ready process failure prediction from XES event logs",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/example/process-failure-predictor",
    packages=find_packages(),
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
    ],
    python_requires=">=3.10",
    install_requires=requirements,
    entry_points={
        "console_scripts": [
            "pfp-train=scripts.train:main",
            "pfp-serve=scripts.serve:main",
        ],
    },
)

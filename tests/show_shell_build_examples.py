"""Shell/Build Execution kategorisi örnekleri"""
from src.jenkins_client import JenkinsClient
from src.analyzer import LogAnalyzer

client = JenkinsClient('http://localhost:8080')
analyzer = LogAnalyzer()

jobs = ['BUILD_SCRIPT_ERROR_JOB', 'PIPELINE_SCRIPT_ERROR_JOB']

print('=' * 80)
print('Shell/Build Execution Kategorisi - Ornek Loglar')
print('=' * 80)

for i, job in enumerate(jobs, 1):
    print(f'\n[{i}] {job}:')
    print('-' * 80)
    
    builds = client.get_builds(job, limit=1)
    if not builds:
        print('Build bulunamadi')
        continue
    
    build = builds[0]
    log = client.get_build_log(job, build['number'])
    
    if not log:
        print('Log bulunamadi')
        continue
    
    analysis = analyzer.analyze_log(log, job_name=job)
    
    print(f'Build: #{build["number"]}')
    print(f'Kategori: {analysis["category"]}')
    print(f'Guven: {analysis["confidence"]*100:.1f}%')
    print(f'\nLog (ilk 1000 karakter):')
    print(log[:1000])
    print('...')
    print('\n' + '=' * 80)


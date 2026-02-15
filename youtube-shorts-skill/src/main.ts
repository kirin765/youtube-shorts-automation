import { spawn } from 'child_process';
import * as path from 'path';

interface PipelineResult {
  success: boolean;
  video_id?: string;
  output_path?: string;
  error?: string;
}

export async function generateShorts(config: any): Promise<PipelineResult> {
  return new Promise((resolve) => {
    const projectPath = '/root/.openclaw/workspace/youtube-shorts-automation';
    
    const proc = spawn('python3', ['scripts/orchestrator.py', '--generate-only'], {
      cwd: projectPath,
      stdio: 'pipe'
    });

    let output = '';
    
    proc.stdout.on('data', (data) => {
      output += data.toString();
    });
    
    proc.stderr.on('data', (data) => {
      output += data.toString();
    });
    
    proc.on('close', (code) => {
      if (code === 0) {
        resolve({ success: true, output_path: output.trim() });
      } else {
        resolve({ success: false, error: output });
      }
    });
  });
}

export async function uploadShorts(config: any): Promise<PipelineResult> {
  return new Promise((resolve) => {
    const projectPath = '/root/.openclaw/workspace/youtube-shorts-automation';
    
    const proc = spawn('python3', ['scripts/orchestrator.py', '--upload-only'], {
      cwd: projectPath,
      stdio: 'pipe'
    });

    let output = '';
    
    proc.stdout.on('data', (data) => {
      output += data.toString();
    });
    
    proc.stderr.on('data', (data) => {
      output += data.toString();
    });
    
    proc.on('close', (code) => {
      if (code === 0) {
        // Extract video ID from output
        const match = output.match(/Video ID: (.+)/);
        resolve({ 
          success: true, 
          video_id: match ? match[1] : 'unknown'
        });
      } else {
        resolve({ success: false, error: output });
      }
    });
  });
}

export async function runFullPipeline(config: any): Promise<PipelineResult> {
  return new Promise((resolve) => {
    const projectPath = '/root/.openclaw/workspace/youtube-shorts-automation';
    
    const proc = spawn('python3', ['scripts/orchestrator.py', '--run'], {
      cwd: projectPath,
      stdio: 'pipe'
    });

    let output = '';
    
    proc.stdout.on('data', (data) => {
      output += data.toString();
    });
    
    proc.stderr.on('data', (data) => {
      output += data.toString();
    });
    
    proc.on('close', (code) => {
      if (code === 0) {
        const match = output.match(/Video ID: (.+)/);
        resolve({ 
          success: true, 
          video_id: match ? match[1] : 'unknown'
        });
      } else {
        resolve({ success: false, error: output });
      }
    });
  });
}

export async function getStatus(): Promise<any> {
  return {
    status: 'ready',
    project_path: '/root/.openclaw/workspace/youtube-shorts-automation'
  };
}

export const skills = {
  'youtube-shorts': {
    generate: generateShorts,
    upload: uploadShorts,
    run: runFullPipeline,
    status: getStatus
  }
};

export default skills;

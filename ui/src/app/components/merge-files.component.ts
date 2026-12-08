import { Component, ChangeDetectionStrategy, ChangeDetectorRef, inject } from '@angular/core';
import { HttpClient, HttpErrorResponse, HttpEventType } from '@angular/common/http';
import { FontAwesomeModule } from '@fortawesome/angular-fontawesome';
import { faArrowUp, faArrowDown, faXmark } from '@fortawesome/free-solid-svg-icons';
import { FormsModule } from '@angular/forms';
import { finalize } from 'rxjs';

@Component({
  selector: 'app-merge-files',
  standalone: true,
  imports: [FormsModule, FontAwesomeModule],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <section class="merge-editor" aria-labelledby="merge-title">
      <div class="p-3 p-md-4">
        <div class="d-flex flex-wrap justify-content-between align-items-start gap-3 mb-4">
          <div><h2 id="merge-title" class="h5 mb-2">Monte sua sequência</h2>
            <p class="text-body-secondary mb-0">Adicione áudios ou vídeos, escolha a ordem e salve tudo em um único arquivo.</p></div>
          <span class="small text-body-secondary">Os originais são preservados</span>
        </div>
        <label class="form-label fw-semibold" for="merge-files">1. Selecione os arquivos</label>
        <input id="merge-files" type="file" class="form-control mb-2" multiple accept="audio/*,video/*,.mkv,.mov,.m4a,.flac,.opus" [disabled]="busy" (change)="selectFiles($event)" aria-describedby="merge-help">
        <p id="merge-help" class="form-text mb-4">De 2 a 50 arquivos, até 10 GB no total. Adicione mais arquivos quando precisar.</p>
        <div class="d-flex justify-content-between align-items-center gap-2 mb-2">
          <h3 class="h6 mb-0">2. Organize a ordem · {{ files.length }} arquivos</h3>
          <button type="button" class="btn btn-sm btn-outline-secondary" [disabled]="busy || !files.length" (click)="clear()">Limpar lista</button>
        </div>
        @if (!files.length) {
          <div class="border rounded bg-body-tertiary p-4 text-center mb-4"><p class="fw-semibold mb-1">Sua sequência começa aqui</p><p class="text-body-secondary mb-0">Os arquivos aparecerão na ordem em que serão reproduzidos.</p></div>
        } @else {
          <ol class="list-group list-group-numbered mb-4">
            @for (file of files; track $index; let index = $index) {
              <li class="list-group-item d-flex flex-wrap align-items-center gap-2 py-3">
                <span class="flex-grow-1 text-break" style="min-width: 8rem; flex-basis: 40%">{{ file.name }} <small class="text-body-secondary">({{ (file.size / 1048576).toFixed(1) }} MB)</small></span>
                <div class="btn-group" role="group" [attr.aria-label]="'Organizar ' + file.name">
                  <button type="button" class="btn btn-outline-secondary" style="min-height:44px;min-width:44px" [disabled]="busy || index === 0" (click)="move(index, -1)" [attr.aria-label]="'Mover para cima: ' + file.name"><fa-icon [icon]="arrowUp" aria-hidden="true" /></button>
                  <button type="button" class="btn btn-outline-secondary" style="min-height:44px;min-width:44px" [disabled]="busy || index === files.length - 1" (click)="move(index, 1)" [attr.aria-label]="'Mover para baixo: ' + file.name"><fa-icon [icon]="arrowDown" aria-hidden="true" /></button>
                  <button type="button" class="btn btn-outline-danger" style="min-height:44px;min-width:44px" [disabled]="busy" (click)="remove(index)" [attr.aria-label]="'Remover: ' + file.name"><fa-icon [icon]="removeIcon" aria-hidden="true" /></button>
                </div>
              </li>
            }
          </ol>
        }
        <h3 class="h6 mb-3">3. Escolha o resultado</h3>
        <div class="row g-3 mb-3">
          <div class="col-md-8"><label for="merge-name" class="form-label">Nome do arquivo</label><input id="merge-name" class="form-control" [(ngModel)]="name" [disabled]="busy" maxlength="100"></div>
          <div class="col-md-4"><label for="merge-format" class="form-label">Formato</label><select id="merge-format" class="form-select" [(ngModel)]="format" (ngModelChange)="clearError()" [disabled]="busy"><option value="mp4">Vídeo · MP4</option><option value="m4a">Áudio · M4A</option></select></div>
        </div>
        <p class="form-text mb-4">{{ format === 'mp4' ? 'Use apenas vídeos. A saída será ajustada para 720p, preservando a proporção.' : 'Extrai e une o áudio de vídeos ou arquivos de áudio.' }} A conversão pode levar alguns minutos.</p>
        <button type="button" class="btn btn-primary px-4 py-2" [disabled]="busy || files.length < 2" (click)="submit()">@if (busy) {<span class="spinner-border spinner-border-sm me-2" aria-hidden="true"></span>}{{ busy ? 'Unindo arquivos…' : files.length < 2 ? 'Selecione pelo menos 2 arquivos' : 'Unir ' + files.length + ' arquivos' }}</button>
        @if (busy) {<div class="mt-3" role="status" aria-live="polite"><p class="small text-body-secondary mb-2">{{ phase === 'upload' ? 'Enviando arquivos: ' + progress + '%' : 'Arquivos recebidos. Convertendo e unindo na ordem escolhida. Mantenha esta página aberta.' }}</p>@if (phase === 'upload') {<div class="progress" role="progressbar" aria-label="Envio dos arquivos" [attr.aria-valuenow]="progress" aria-valuemin="0" aria-valuemax="100"><div class="progress-bar" [style.width.%]="progress"></div></div>}</div>}
        @if (error) {<div class="alert alert-danger mt-3 mb-0" role="alert">{{ error }}</div>}
        @if (filename) {<div class="alert alert-success mt-3 mb-0" role="status"><p class="fw-semibold mb-1">Arquivo pronto!</p><p class="text-break mb-3">{{ filename }} foi salvo na pasta de downloads configurada.</p><a class="btn btn-success" [href]="resultLink" download>Baixar arquivo final</a></div>}
      </div>
    </section>
  `,
})
export class MergeFilesComponent {
  private http = inject(HttpClient);
  private cdr = inject(ChangeDetectorRef);
  readonly arrowUp = faArrowUp;
  readonly arrowDown = faArrowDown;
  readonly removeIcon = faXmark;
  files: File[] = [];
  private resetResult() { this.error = ''; this.filename = ''; this.resultLink = ''; }
  name = 'Minha sequência';
  format = 'mp4';
  busy = false;
  progress = 0;
  phase: 'upload' | 'merge' = 'upload';
  error = '';
  filename = '';
  resultLink = '';
  clearError() { this.error = ''; }
  selectFiles(event: Event) {
    const input = event.target as HTMLInputElement;
    this.files = [...this.files, ...Array.from(input.files || [])];
    input.value = '';
    this.resetResult();
  }
  move(index: number, direction: number) {
    const next = [...this.files];
    [next[index], next[index + direction]] = [next[index + direction], next[index]];
    this.files = next;
    this.resetResult();
  }
  remove(index: number) { this.files = this.files.filter((_, i) => i !== index); this.resetResult(); }
  clear() { this.files = []; this.resetResult(); }
  submit() {
    if (this.busy || this.files.length < 2) return;
    if (this.files.length > 50 || this.files.reduce((sum, file) => sum + file.size, 0) > 10 * 1024 ** 3) {
      this.error = 'Selecione de 2 a 50 arquivos, com até 10 GB no total.';
      return;
    }
    if (this.format === 'mp4' && this.files.some(file => file.type.startsWith('audio/'))) {
      this.error = 'Para unir arquivos de áudio, escolha Áudio · M4A no formato de saída.';
      return;
    }
    this.busy = true;
    this.error = ''; this.filename = ''; this.progress = 0; this.phase = 'upload';
    const body = new FormData();
    body.append('format', this.format);
    body.append('name', this.name);
    this.files.forEach(file => body.append('files', file, file.name));
    this.http.post<{ status: string; filename: string }>('merge-upload', body, { observe: 'events', reportProgress: true }).pipe(
      finalize(() => { this.busy = false; this.cdr.markForCheck(); }),
    ).subscribe({
      next: event => {
        if (event.type === HttpEventType.UploadProgress) {
          this.progress = event.total ? Math.round(event.loaded * 100 / event.total) : 0;
          if (this.progress === 100) this.phase = 'merge';
        } else if (event.type === HttpEventType.Response && event.body) {
          this.filename = event.body.filename;
          this.resultLink = 'download/' + encodeURIComponent(this.filename);
        }
        this.cdr.markForCheck();
      },
      error: (error: HttpErrorResponse) => {
        this.error = typeof error.error === 'string' ? error.error : 'Não foi possível unir os arquivos. Verifique a conexão e tente novamente.';
        this.cdr.markForCheck();
      },
    });
  }
}

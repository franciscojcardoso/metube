import { Component, ChangeDetectionStrategy, ChangeDetectorRef, Input, inject } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { finalize } from 'rxjs';
import { Download } from '../interfaces';
import { DownloadsService } from '../services/downloads.service';

@Component({
  selector: 'app-rename-download',
  standalone: true,
  imports: [FormsModule],
  changeDetection: ChangeDetectionStrategy.OnPush,
  styles: [':host { display: block; } .btn, .form-control { min-height: 44px; }'],
  template: `
    @if (editing) {
      <div class="mt-2" role="group" [attr.aria-label]="'Nome final de ' + item.title">
        <label class="form-label small" [for]="inputId">Nome do arquivo final</label>
        <div class="d-flex flex-wrap gap-2">
          <input [id]="inputId" class="form-control form-control-sm" style="flex: 1 1 14rem; min-width: 0" [(ngModel)]="draft" [disabled]="saving" maxlength="180" autocomplete="off" (keydown.enter)="save(); $event.preventDefault()" (keydown.escape)="cancel()" [attr.aria-describedby]="inputId + '-hint'">
          <button type="button" class="btn btn-sm btn-primary" [disabled]="saving || !draft.trim()" (click)="save()">{{ saving ? 'Salvando…' : 'Salvar nome' }}</button>
          <button type="button" class="btn btn-sm btn-outline-secondary" [disabled]="saving" (click)="cancel()">Cancelar</button>
        </div>
        <p [id]="inputId + '-hint'" class="form-text mb-0">A extensão é mantida automaticamente. Durante o download, o nome será aplicado após a montagem do arquivo.</p>
        @if (error) {<p class="text-danger small mt-2 mb-0" role="alert">{{ error }}</p>}
      </div>
    } @else {
      <button [id]="inputId + '-trigger'" type="button" class="btn btn-sm btn-outline-secondary mt-2" (click)="begin()" [disabled]="item.status === 'transcribing' || item.status === 'processing'" [attr.aria-label]="'Renomear arquivo: ' + item.title">Renomear</button>
      @if (item.final_name && item.status !== 'finished') {<span class="small text-body-secondary ms-2">Nome final: {{ item.final_name }}</span>}
      @if (message) {<p class="small text-body-secondary mt-1 mb-0" role="status">{{ message }}</p>}
    }
  `,
})
export class RenameDownloadComponent {
  @Input({ required: true }) item!: Download;
  @Input({ required: true }) downloadId!: string;
  private downloads = inject(DownloadsService);
  private cdr = inject(ChangeDetectorRef);
  private static nextId = 0;
  readonly inputId = `final-filename-${RenameDownloadComponent.nextId++}`;
  editing = false;
  saving = false;
  draft = '';
  error = '';
  message = '';
  begin() {
    this.draft = this.item.final_name || this.item.title;
    this.editing = true;
    this.error = ''; this.message = '';
    // Focus after Angular renders the inline form, without scrolling the row away.
    setTimeout(() => document.getElementById(this.inputId)?.focus({ preventScroll: true }));
  }
  private restoreFocus() { setTimeout(() => document.getElementById(this.inputId + '-trigger')?.focus({ preventScroll: true })); }
  cancel() { if (!this.saving) { this.editing = false; this.restoreFocus(); } }
  save() {
    if (this.saving || !this.draft.trim()) return;
    this.saving = true;
    this.error = '';
    this.downloads.rename(this.downloadId, this.draft.trim()).pipe(
      finalize(() => { this.saving = false; this.cdr.markForCheck(); }),
    ).subscribe({
      next: result => {
        if (result.status === 'error') {
          this.error = result.msg || 'Não foi possível salvar o nome. Tente novamente.';
        } else {
          this.editing = false;
          this.restoreFocus();
          this.message = this.item.status === 'finished' ? 'Arquivo renomeado.' : 'Nome salvo. Será aplicado ao arquivo final.';
        }
        this.cdr.markForCheck();
      },
      error: () => {
        this.error = 'Não foi possível salvar o nome. Verifique a conexão e tente novamente.';
        this.cdr.markForCheck();
      },
    });
  }
}

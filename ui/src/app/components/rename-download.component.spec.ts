import { TestBed } from '@angular/core/testing';
import { Subject } from 'rxjs';
import { RenameDownloadComponent } from './rename-download.component';
import { DownloadsService } from '../services/downloads.service';
import { Download, Status } from '../interfaces';

describe('RenameDownloadComponent', () => {
  let result: Subject<Status>;
  let rename: ReturnType<typeof vi.fn>;
  beforeEach(() => {
    result = new Subject<Status>();
    rename = vi.fn().mockReturnValue(result.asObservable());
    TestBed.configureTestingModule({
      imports: [RenameDownloadComponent],
      providers: [{ provide: DownloadsService, useValue: { rename } }],
    });
  });

  it('only saves an edited name on explicit confirmation and prevents duplicate requests', () => {
    const fixture = TestBed.createComponent(RenameDownloadComponent);
    fixture.componentRef.setInput('item', { title: 'Original', status: 'downloading' } as Download);
    fixture.componentRef.setInput('downloadId', 'download-key');
    const component = fixture.componentInstance;
    component.begin();
    component.draft = 'Minha gravação';
    expect(rename).not.toHaveBeenCalled();
    component.save();
    component.save();
    expect(rename).toHaveBeenCalledExactlyOnceWith('download-key', 'Minha gravação');
    result.next({ status: 'ok' });
    result.complete();
    fixture.detectChanges();
    expect(component.editing).toBe(false);
    expect(component.saving).toBe(false);
    expect(fixture.nativeElement.textContent).toContain('Será aplicado ao arquivo final');
  });

  it('keeps the draft editable after a server validation error', () => {
    const fixture = TestBed.createComponent(RenameDownloadComponent);
    fixture.componentRef.setInput('item', { title: 'Original', status: 'pending' } as Download);
    fixture.componentRef.setInput('downloadId', 'download-key');
    const component = fixture.componentInstance;
    component.begin();
    component.draft = '../bad';
    component.save();
    result.next({ status: 'error', msg: 'Use um nome sem barras.' });
    result.complete();
    fixture.detectChanges();
    expect(component.editing).toBe(true);
    expect(component.draft).toBe('../bad');
    expect(fixture.nativeElement.querySelector('[role="alert"]').textContent).toContain('sem barras');
  });
});

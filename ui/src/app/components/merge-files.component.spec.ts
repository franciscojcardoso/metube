import { TestBed } from '@angular/core/testing';
import { HttpClient, HttpEventType, HttpResponse } from '@angular/common/http';
import { Subject } from 'rxjs';
import { MergeFilesComponent } from './merge-files.component';

describe('MergeFilesComponent', () => {
  let requests: { body: FormData }[];
  let events: Subject<unknown>;
  beforeEach(() => {
    requests = [];
    events = new Subject();
    TestBed.configureTestingModule({
      imports: [MergeFilesComponent],
      providers: [{ provide: HttpClient, useValue: { post: (_url: string, body: FormData) => {
        requests.push({ body });
        return events.asObservable();
      } } }],
    });
  });

  it('sends files in the edited playback order and exposes the result', () => {
    const fixture = TestBed.createComponent(MergeFilesComponent);
    const component = fixture.componentInstance;
    const first = new File(['a'], 'first.mp4', { type: 'video/mp4' });
    const second = new File(['b'], 'second.mp4', { type: 'video/mp4' });
    component.files = [first, second];
    component.move(1, -1);
    component.submit();
    component.submit();
    expect(requests.length).toBe(1);
    expect(requests[0].body.getAll('files').map(file => (file as File).name)).toEqual(['second.mp4', 'first.mp4']);
    events.next({ type: HttpEventType.UploadProgress, loaded: 100, total: 100 });
    expect(component.phase).toBe('merge');
    events.next(new HttpResponse({ body: { status: 'ok', filename: 'sequence.mp4' } }));
    events.complete();
    expect(component.busy).toBe(false);
    expect(component.resultLink).toBe('download/sequence.mp4');
    component.move(0, 1);
    expect(component.filename).toBe('');
  });

  it('preserves the selection and explains how to resolve audio in MP4 mode', () => {
    const component = TestBed.createComponent(MergeFilesComponent).componentInstance;
    component.files = [new File(['a'], 'a.mp3', { type: 'audio/mpeg' }), new File(['b'], 'b.mp4', { type: 'video/mp4' })];
    component.submit();
    expect(requests.length).toBe(0);
    expect(component.files.length).toBe(2);
    expect(component.error).toContain('M4A');
  });
});

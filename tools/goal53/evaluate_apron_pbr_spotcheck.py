from pathlib import Path
import hashlib, json, re, struct, subprocess
root=Path(__file__).resolve().parents[2]
label='goal53-apron-pbr-20261116'
package=root/'unreal/RampLabViewer/Intermediate/goal53-apron-pbr-package/Windows/RampLabViewer.exe'
package_log=root/'evidence/goal53/runtime/goal53-apron-pbr-package.log'
if not package.is_file() or 'BUILD SUCCESSFUL' not in package_log.read_text(encoding='utf-8',errors='replace'):
 raise RuntimeError('Successful packaged build and executable are required')
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest().upper()
views=[]
for name,camera in [('airport-overview','Airport Overview'),('apron-operation','Apron')]:
 image=root/'evidence/goal53/after'/f'{label}-{name}.png'
 log=root/'evidence/goal53/runtime'/f'{label}-{name}.log'
 if not image.is_file() or not log.is_file(): raise RuntimeError(f'Missing packaged {name} evidence')
 header=image.read_bytes()[:24]
 if header[:8]!=b'\x89PNG\r\n\x1a\n': raise RuntimeError(f'Invalid PNG: {image}')
 width,height=struct.unpack('>II',header[16:24])
 text=log.read_text(encoding='utf-8',errors='replace')
 if f"Camera preset applied: name='{camera}'" not in text: raise RuntimeError(f'Wrong camera in {name}')
 fps=[float(v) for v in re.findall(r'approximate_fps=([0-9.]+)',text)]
 stalls=[int(v) for v in re.findall(r'frames_over_500ms=([0-9]+)',text)]
 live='Goal 52 screenshot state:' in text
 if not fps or not stalls or not live: raise RuntimeError(f'Missing live/performance evidence in {name}')
 views.append({'id':name,'camera':camera,'image':image.relative_to(root).as_posix(),'image_sha256':sha(image),'resolution':f'{width}x{height}','runtime_log':log.relative_to(root).as_posix(),'runtime_log_sha256':sha(log),'simulation_state_captured':live,'fps_samples_observed':fps,'frames_over_500ms_samples':stalls})
index={'source_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip(),'runtime':'Packaged Win64 Development game','package':package.relative_to(root).as_posix(),'package_sha256':sha(package),'package_build_log':package_log.relative_to(root).as_posix(),'requested_resolution':'1920x1200','working_tree_build_note':'Package includes the PBR material source changes recorded with this index, plus pre-existing local camera, engine-config, and runtime-config edits. Simulator and scenario files are unchanged.','material':{'asset':'/Game/Goal53/Materials/M_RampLabApronConcretePBR','source':'Poly Haven Concrete Floor 01','license':'CC0 1.0 Universal','physical_tile_width_m':2,'channels':['albedo','OpenGL tangent-space normal','roughness']},'views':views}
idx=root/'evidence/goal53/runtime'/f'{label}-capture-index.json'
idx.write_text(json.dumps(index,indent=2)+'\n',encoding='utf-8')
allfps=[v for r in views for v in r['fps_samples_observed']]
allstalls=[v for r in views for v in r['frames_over_500ms_samples']]
eval={'status':'PAVEMENT_PBR_SPOTCHECK_ONLY_VISUAL_AND_FULL_PERFORMANCE_GATES_FAIL','capture_index':idx.relative_to(root).as_posix(),'summary':{'captured_views':len(views),'all_views_1920x1200':all(v['resolution']=='1920x1200' for v in views),'all_views_have_live_simulator_state':all(v['simulation_state_captured'] for v in views),'fps_sample_count':len(allfps),'fps_min':min(allfps),'fps_max':max(allfps),'all_samples_at_least_45_fps':all(v>=45 for v in allfps),'all_sampled_frames_over_500ms_zero':all(v==0 for v in allstalls)},'visual_review':{'visible_tile_grid':'Improved in the two inspected packaged views; the previous conspicuous concrete noise pattern is not visible.','pavement_material':'FAIL; the apron still reads pale and visually smooth at these camera distances, with insufficient visible macro variation and wear.','airport_composition':'FAIL; overview remains sparse, with broad empty terrain and disconnected airport surfaces.','three_portfolio_views':'NOT EVALUATED by this two-view spotcheck; prior full review remains FAIL.','human_asset_action_required':False},'simulator_authority':'Only the viewer-side apron material assignment changed. Simulator geometry, dimensions, routing, and scenario are unchanged.','kauo_status':'DATA_BLOCKED','cesium_for_unreal':'Available locally, version 2.29.1, Apache-2.0'}
(root/'evidence/goal53/runtime'/f'{label}-evaluation.json').write_text(json.dumps(eval,indent=2)+'\n',encoding='utf-8')
print(json.dumps(eval,indent=2))

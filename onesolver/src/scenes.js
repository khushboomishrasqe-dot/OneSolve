/* OneSolver — real-time 3D scenes (WebGL, Three.js loaded on demand)
   Scenes: bg (site-wide energy field), knot (3D showcase, draggable), concept (wireframe → design) */
(function () {
  'use strict';
  var d = document, w = window;
  if (w.__OS_SCENES__) return;
  w.__OS_SCENES__ = true;
  var reduce = !!(w.matchMedia && w.matchMedia('(prefers-reduced-motion: reduce)').matches);
  var selfSrc = d.currentScript ? d.currentScript.src : '';
  var pointer = { x: 0, y: 0 };
  w.addEventListener('pointermove', function (e) {
    pointer.x = (e.clientX / Math.max(1, w.innerWidth)) * 2 - 1;
    pointer.y = -((e.clientY / Math.max(1, w.innerHeight)) * 2 - 1);
  }, { passive: true });

  function $$(s) { return Array.prototype.slice.call(d.querySelectorAll(s)); }
  function v3(hex) {
    return { x: ((hex >> 16) & 255) / 255, y: ((hex >> 8) & 255) / 255, z: (hex & 255) / 255 };
  }
  /* black / red / white palette: near-black, deep red, red, white */
  var C = { a: 0x1a0205, b: 0xa80c22, c: 0xff1e38, d: 0xffffff };

  /* ---------- shaders ---------- */
  var VS_STD = [
    'varying vec3 vN;varying vec3 vV;varying float vDisp;',
    'void main(){',
    '  vec4 mv=modelViewMatrix*vec4(position,1.0);',
    '  vN=normalize(normalMatrix*normal);vV=normalize(-mv.xyz);vDisp=0.0;',
    '  gl_Position=projectionMatrix*mv;',
    '}'
  ].join('\n');

  var FS_IRID = [
    'uniform vec3 uA;uniform vec3 uB;uniform vec3 uC;uniform vec3 uD;',
    'varying vec3 vN;varying vec3 vV;varying float vDisp;',
    'void main(){',
    '  vec3 N=normalize(vN);vec3 V=normalize(vV);',
    '  float ndv=max(dot(N,V),0.0);float fres=pow(1.0-ndv,2.4);',
    '  float band=clamp(N.y*0.5+0.5+N.x*0.18+vDisp*2.2,0.0,1.0);',
    '  vec3 col=mix(uA,uB,smoothstep(0.05,0.5,band));',
    '  col=mix(col,uC,smoothstep(0.45,0.82,band));',
    '  col=mix(col,uD,smoothstep(0.86,1.0,band+N.x*0.12));',
    '  vec3 L=normalize(vec3(0.55,0.75,0.6));float diff=max(dot(N,L),0.0);',
    '  float spec=pow(max(dot(N,normalize(L+V)),0.0),64.0);',
    '  float spec2=pow(max(dot(N,normalize(vec3(-0.6,-0.2,0.7)+V)),0.0),22.0);',
    '  col=col*(0.30+0.78*diff)+vec3(1.0)*spec*0.9+uD*spec2*0.35;',
    '  col+=mix(uD,vec3(1.0),0.3)*fres*1.1;',
    '  col=mix(vec3(0.012,0.012,0.014),col,0.22+0.78*smoothstep(0.0,0.5,ndv+diff*0.5));',
    '  gl_FragColor=vec4(col,1.0);',
    '}'
  ].join('\n');

  var FS_GLASS = [
    'uniform vec3 uB;uniform vec3 uD;',
    'varying vec3 vN;varying vec3 vV;',
    'void main(){',
    '  vec3 N=normalize(vN);vec3 V=normalize(vV);',
    '  float f=pow(1.0-abs(dot(N,V)),2.0);',
    '  vec3 col=mix(uB,uD,N.y*0.5+0.5)*(0.22+1.5*f);',
    '  gl_FragColor=vec4(col,0.16+0.84*f);',
    '}'
  ].join('\n');

  var VS_UV = 'varying vec2 vUv;void main(){vUv=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.0);}';

  var FS_HALO = [
    'varying vec2 vUv;uniform vec3 uB;uniform vec3 uC;uniform float uOpacity;',
    'void main(){',
    '  float dd=length(vUv-0.5)*2.0;float a=pow(smoothstep(1.0,0.0,dd),2.3);',
    '  vec3 col=mix(uB,uC,vUv.x*0.9+vUv.y*0.1);',
    '  gl_FragColor=vec4(col,a*uOpacity);',
    '}'
  ].join('\n');

  var FS_CONCEPT = [
    'varying vec2 vUv;uniform float uTime;uniform float uFill;',
    'float sdBox(vec2 p,vec2 c,vec2 h,float r){vec2 q=abs(p-c)-h+r;return length(max(q,0.0))+min(max(q.x,q.y),0.0)-r;}',
    'vec3 aurora(float x){x=clamp(x,0.0,1.0);vec3 c1=mix(vec3(0.42,0.0,0.05),vec3(1.0,0.12,0.22),smoothstep(0.0,0.45,x));vec3 c2=mix(vec3(1.0,0.12,0.22),vec3(1.0,0.86,0.87),smoothstep(0.55,1.0,x));return mix(c1,c2,smoothstep(0.4,0.6,x));}',
    'void el(vec2 p,vec2 c,vec2 h,float r,int kind,inout vec3 col,inout float a){',
    '  float dd=sdBox(p,c,h,r);',
    '  float st=clamp((c.x+1.2)/2.4,0.0,1.0)*0.45;',
    '  float rev=smoothstep(0.0,1.0,uFill*1.75-st);',
    '  float line=smoothstep(0.011,0.003,abs(dd))*(1.0-rev)*0.55;',
    '  col=mix(col,vec3(1.0,0.82,0.84),line);a=max(a,line);',
    '  float inside=smoothstep(0.006,-0.006,dd);',
    '  vec3 fc=vec3(0.0);float fa=0.0;',
    '  if(kind==1){fc=vec3(0.93,0.94,1.0);fa=0.94;}',
    '  else if(kind==2){fc=aurora(c.x*0.4+0.5+uTime*0.06);fa=1.0;}',
    '  else if(kind==3){fc=vec3(0.09,0.075,0.08);fa=0.94;}',
    '  else if(kind==5){fc=aurora(p.x*0.5+0.5+uTime*0.08);fa=1.0;}',
    '  else if(kind==7){fc=vec3(0.93,0.94,1.0);fa=0.42;}',
    '  else if(kind==6){vec2 q=p-c;fc=aurora(q.x*0.8+q.y*0.6+0.5+uTime*0.1);float bl=smoothstep(0.3,0.0,length(q-vec2(0.1*sin(uTime),0.06*cos(uTime*1.3))));fc=mix(fc*0.5,vec3(1.0),bl*0.6);fa=1.0;}',
    '  if(kind==3){float b=smoothstep(0.012,0.003,abs(dd))*rev;col=mix(col,aurora(c.x*0.4+0.5),b*0.85);a=max(a,b*0.85);}',
    '  fa*=inside*rev;col=mix(col,fc,fa);a=max(a,fa);',
    '}',
    'void main(){',
    '  vec2 p=(vUv-0.5)*vec2(2.56,1.6);',
    '  vec3 col=vec3(0.035,0.03,0.032);float a=0.0;',
    '  float win=sdBox(p,vec2(0.0),vec2(1.2,0.74),0.06);',
    '  a=smoothstep(0.008,-0.008,win);',
    '  float bd=smoothstep(0.014,0.004,abs(win));col=mix(col,aurora(vUv.x+uTime*0.05),bd*0.9);a=max(a,bd);',
    '  el(p,vec2(0.0,0.67),vec2(0.42,0.028),0.028,3,col,a);',
    '  float dots=smoothstep(0.03,0.022,length(vec2(abs(p.x+1.04)-0.06,p.y-0.67)));col=mix(col,vec3(0.85,0.7,0.72),dots*0.8);a=max(a,dots*0.8);',
    '  el(p,vec2(-1.0,0.52),vec2(0.09,0.035),0.02,2,col,a);',
    '  el(p,vec2(-0.2,0.52),vec2(0.07,0.012),0.012,7,col,a);',
    '  el(p,vec2(0.02,0.52),vec2(0.07,0.012),0.012,7,col,a);',
    '  el(p,vec2(0.24,0.52),vec2(0.07,0.012),0.012,7,col,a);',
    '  el(p,vec2(0.46,0.52),vec2(0.07,0.012),0.012,7,col,a);',
    '  el(p,vec2(1.0,0.52),vec2(0.12,0.035),0.035,2,col,a);',
    '  el(p,vec2(-0.62,0.29),vec2(0.50,0.05),0.02,1,col,a);',
    '  el(p,vec2(-0.74,0.16),vec2(0.38,0.05),0.02,5,col,a);',
    '  el(p,vec2(-0.80,0.04),vec2(0.32,0.016),0.016,7,col,a);',
    '  el(p,vec2(-0.87,-0.01),vec2(0.25,0.016),0.016,7,col,a);',
    '  el(p,vec2(-0.95,-0.14),vec2(0.17,0.05),0.05,2,col,a);',
    '  el(p,vec2(-0.55,-0.14),vec2(0.16,0.05),0.05,0,col,a);',
    '  el(p,vec2(0.58,0.13),vec2(0.54,0.31),0.05,6,col,a);',
    '  for(int i=0;i<3;i++){',
    '    float cx=-0.8+float(i)*0.8;',
    '    el(p,vec2(cx,-0.5),vec2(0.36,0.13),0.04,3,col,a);',
    '    el(p,vec2(cx-0.24,-0.46),vec2(0.045,0.045),0.02,2,col,a);',
    '    el(p,vec2(cx+0.05,-0.45),vec2(0.2,0.016),0.016,1,col,a);',
    '    el(p,vec2(cx-0.02,-0.53),vec2(0.13,0.012),0.012,7,col,a);',
    '  }',
    '  gl_FragColor=vec4(col,a);',
    '}'
  ].join('\n');

  /* ---------- site-wide background: flowing red energy field ---------- */
  var VS_BG = 'varying vec2 vUv;void main(){vUv=uv;gl_Position=vec4(position.xy,0.0,1.0);}';
  var FS_BG = [
    'varying vec2 vUv;uniform vec2 uRes;uniform float uTime;uniform float uScroll;uniform vec2 uMouse;uniform float uGain;',
    'float hash(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}',
    'float noise(vec2 p){vec2 i=floor(p),f=fract(p);vec2 u=f*f*(3.0-2.0*f);',
    '  return mix(mix(hash(i),hash(i+vec2(1.0,0.0)),u.x),mix(hash(i+vec2(0.0,1.0)),hash(i+vec2(1.0,1.0)),u.x),u.y);}',
    'float fbm(vec2 p){float v=0.0,a=0.5;mat2 m=mat2(1.6,1.2,-1.2,1.6);for(int i=0;i<5;i++){v+=a*noise(p);p=m*p;a*=0.5;}return v;}',
    'void main(){',
    '  vec2 p=(vUv-0.5)*vec2(uRes.x/uRes.y,1.0);',
    '  float t=uTime*0.045;',
    '  vec2 q=p*1.25+vec2(0.0,uScroll*0.22);',
    '  vec2 w1=vec2(fbm(q+vec2(0.0,t)),fbm(q+vec2(5.2,1.3)-t*0.8));',
    '  vec2 w2=vec2(fbm(q+2.6*w1+vec2(1.7,9.2)+t*0.6),fbm(q+2.6*w1+vec2(8.3,2.8)-t*0.5));',
    '  float f=fbm(q+2.8*w2);',
    '  float vein=pow(1.0-abs(f*2.0-1.0),7.0);',
    '  float body=smoothstep(0.32,0.86,f);',
    '  vec3 deep=vec3(0.30,0.0,0.03);vec3 red=vec3(1.0,0.07,0.16);vec3 hot=vec3(1.0,0.86,0.87);',
    '  vec3 col=vec3(0.010,0.010,0.012);',
    '  col+=deep*body*0.8;',
    '  col+=red*pow(body,2.6)*0.6;',
    '  col+=hot*vein*0.42*smoothstep(0.35,0.8,f);',
    '  vec2 g=vUv*uRes/3.0;vec2 id=floor(g);vec2 fz=fract(g)-0.5;',
    '  float h=hash(id);float tw=0.5+0.5*sin(uTime*1.3+h*40.0);',
    '  vec2 off=(vec2(hash(id+3.1),hash(id+7.7))-0.5)*0.7;',
    '  float star=smoothstep(0.09,0.0,length(fz-off))*step(0.93,h)*tw;',
    '  col+=vec3(1.0,0.9,0.9)*star*0.5;',
    '  vec2 m=(uMouse-0.5)*vec2(uRes.x/uRes.y,1.0);float dm=length(p-m);',
    '  col+=red*0.14*exp(-dm*dm*4.0)+vec3(1.0)*0.03*exp(-dm*dm*16.0);',
    '  col+=deep*0.22*smoothstep(-0.2,1.1,vUv.y);',
    '  float vig=smoothstep(1.45,0.3,length(p*vec2(0.75,1.0)));col*=mix(0.35,1.0,vig);',
    '  col*=uGain;',
    '  col+=(hash(gl_FragCoord.xy+fract(uTime))-0.5)*0.012;',
    '  gl_FragColor=vec4(col,1.0);',
    '}'
  ].join('\n');

  /* ---------- three loader ---------- */
  var threePromise = null;
  function loadThree() {
    if (w.THREE) return Promise.resolve(w.THREE);
    if (threePromise) return threePromise;
    threePromise = new Promise(function (resolve, reject) {
      var inline = d.getElementById('os-three-src');
      if (inline) {
        var s = d.createElement('script');
        s.textContent = inline.textContent;
        try { d.head.appendChild(s); } catch (e) { reject(e); return; }
        /* inline scripts do not fire load events, so check right away */
        if (w.THREE) resolve(w.THREE); else reject(new Error('three missing'));
        return;
      }
      var s2 = d.createElement('script');
      s2.src = selfSrc.replace(/[^/]*$/, 'vendor/three.iife.min.js');
      s2.onload = function () { w.THREE ? resolve(w.THREE) : reject(new Error('three missing')); };
      s2.onerror = function () { reject(new Error('three failed to load')); };
      d.head.appendChild(s2);
    });
    return threePromise;
  }
  function webglOK() {
    try {
      var c = d.createElement('canvas');
      var gl = c.getContext('webgl2') || c.getContext('webgl');
      if (!gl) return false;
      var lose = gl.getExtension('WEBGL_lose_context');
      if (lose) lose.loseContext();
      return true;
    } catch (e) { return false; }
  }

  /* ---------- scene base ---------- */
  function base(THREE, canvas, opts) {
    var renderer = new THREE.WebGLRenderer({ canvas: canvas, antialias: true, alpha: true, powerPreference: 'high-performance' });
    renderer.setClearColor(0x000000, 0);
    var scene = new THREE.Scene();
    var camera = new THREE.PerspectiveCamera(opts.fov || 40, 1, 0.1, 100);
    camera.position.z = opts.z || 6;
    var inst = { canvas: canvas, renderer: renderer, scene: scene, camera: camera, running: false, raf: 0, time: Math.random() * 20, mx: 0, my: 0, frames: 0, acc: 0, pr: Math.min(w.devicePixelRatio || 1, w.innerWidth < 700 ? 1.5 : 2) };
    function resize() {
      var p = canvas.parentElement; if (!p) return;
      var cw = p.clientWidth, ch = p.clientHeight;
      if (!cw || !ch) return;
      renderer.setPixelRatio(inst.pr);
      renderer.setSize(cw, ch, false);
      camera.aspect = cw / ch; camera.updateProjectionMatrix();
      if (inst.layout) inst.layout(cw, ch);
      if (!inst.running) renderer.render(scene, camera);
    }
    function loop(now) {
      if (!inst.running) return;
      inst.raf = requestAnimationFrame(loop);
      /* scenes with a frame cap (the background) skip frames instead of rendering at full rate */
      if (inst.minDt && now - (inst.lastRender || 0) < inst.minDt * 1000) return;
      inst.lastRender = now;
      var dt = Math.min((now - inst.last) / 1000, 0.05); inst.last = now;
      inst.time += dt;
      if (inst.update) inst.update(inst.time, dt);
      renderer.render(scene, camera);
      if (inst.frames < 90) {
        inst.frames++; inst.acc += dt;
        if (inst.frames === 90 && inst.acc / 90 > (inst.minDt ? inst.minDt * 1.35 : 0.036)) {
          if (inst.pr > 1) { inst.pr = 1; resize(); }
          if (inst.slow) inst.slow();
        }
      }
    }
    inst.resize = resize;
    inst.start = function () {
      resize();
      if (inst.running) return;
      inst.running = true; inst.last = performance.now();
      inst.raf = requestAnimationFrame(loop);
    };
    inst.stop = function () { inst.running = false; cancelAnimationFrame(inst.raf); };
    canvas.addEventListener('webglcontextlost', function (e) { e.preventDefault(); inst.stop(); });
    canvas.addEventListener('webglcontextrestored', function () { inst.start(); });
    w.addEventListener('resize', resize);
    return inst;
  }

  function uni(hex) { var c = v3(hex); return new (w.THREE.Vector3)(c.x, c.y, c.z); }
  function colors() {
    return { uA: { value: uni(C.a) }, uB: { value: uni(C.b) }, uC: { value: uni(C.c) }, uD: { value: uni(C.d) } };
  }

  /* ---------- draggable showcase ---------- */
  function createKnot(THREE, canvas) {
    var inst = base(THREE, canvas, { fov: 36, z: 5.4 });
    var group = new THREE.Group(); inst.scene.add(group);
    var mats = {
      iridescent: new THREE.ShaderMaterial({ uniforms: colors(), vertexShader: VS_STD, fragmentShader: FS_IRID }),
      glass: new THREE.ShaderMaterial({ uniforms: colors(), vertexShader: VS_STD, fragmentShader: FS_GLASS, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide }),
      wire: new THREE.MeshBasicMaterial({ color: 0xff2a40, wireframe: true, transparent: true, opacity: 0.9 })
    };
    var solid = new THREE.Mesh(new THREE.TorusKnotGeometry(1, 0.33, 220, 36, 2, 3), mats.iridescent);
    var wire = new THREE.Mesh(new THREE.TorusKnotGeometry(1, 0.33, 130, 14, 2, 3), mats.wire);
    wire.visible = false;
    group.add(solid); group.add(wire);
    var halo = new THREE.Mesh(new THREE.PlaneGeometry(6.5, 6.5), new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
      uniforms: { uB: { value: uni(C.b) }, uC: { value: uni(C.c) }, uOpacity: { value: 0.34 } },
      vertexShader: VS_UV, fragmentShader: FS_HALO
    }));
    halo.position.z = -1.6; inst.scene.add(halo);

    var drag = false, lx = 0, ly = 0, vx = 0, vy = 0;
    canvas.addEventListener('pointerdown', function (e) { drag = true; lx = e.clientX; ly = e.clientY; try { canvas.setPointerCapture(e.pointerId); } catch (err) {} });
    canvas.addEventListener('pointermove', function (e) {
      if (!drag) return;
      vx = (e.clientX - lx) * 0.008; vy = (e.clientY - ly) * 0.008; lx = e.clientX; ly = e.clientY;
      group.rotation.y += vx; group.rotation.x = Math.max(-1.2, Math.min(1.2, group.rotation.x + vy));
    });
    function end() { drag = false; }
    canvas.addEventListener('pointerup', end); canvas.addEventListener('pointercancel', end);
    canvas.addEventListener('pointerleave', end);

    inst.layout = function (cw, ch) {
      var a = cw / ch;
      /* bounding radius of the knot is about 1.91 units; keep it inside the frame */
      var halfH = Math.tan((36 * Math.PI / 180) / 2) * 5.4;
      group.scale.setScalar(Math.min(1, halfH * 0.82 / 1.91));
      /* narrow box: leave room for the mode switcher that sits at the bottom */
      group.scale.multiplyScalar(a < 1.25 ? 0.8 : 1);
      group.position.y = a < 1.25 ? halfH * 0.17 : 0;
    };
    inst.update = function () {
      if (!drag) {
        vx += (0.0045 - vx) * 0.02; vy *= 0.92;
        group.rotation.y += vx; group.rotation.x = Math.max(-1.2, Math.min(1.2, group.rotation.x + vy));
      }
    };
    inst.setMode = function (mode) {
      solid.visible = mode !== 'wire'; wire.visible = mode === 'wire';
      solid.material = mode === 'glass' ? mats.glass : mats.iridescent;
    };
    var id = canvas.getAttribute('data-scene-id');
    d.addEventListener('os:mode', function (e) { if (e.detail && e.detail.scene === id) inst.setMode(e.detail.mode); });
    return inst;
  }

  /* ---------- wireframe → design concept ---------- */
  function createConcept(THREE, canvas) {
    var inst = base(THREE, canvas, { fov: 34, z: 3.9 });
    var mat = new THREE.ShaderMaterial({ transparent: true, uniforms: { uTime: { value: 0 }, uFill: { value: 0 } }, vertexShader: VS_UV, fragmentShader: FS_CONCEPT });
    var plane = new THREE.Mesh(new THREE.PlaneGeometry(2.56, 1.6), mat);
    inst.scene.add(plane);
    var halo = new THREE.Mesh(new THREE.PlaneGeometry(6, 6), new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
      uniforms: { uB: { value: uni(C.b) }, uC: { value: uni(C.a) }, uOpacity: { value: 0.3 } },
      vertexShader: VS_UV, fragmentShader: FS_HALO
    }));
    halo.position.z = -1.2; inst.scene.add(halo);
    var hover = false, fill = 0;
    var box = canvas.parentElement;
    if (box) {
      box.addEventListener('pointerenter', function () { hover = true; });
      box.addEventListener('pointerleave', function () { hover = false; });
    }
    inst.layout = function (cw, ch) {
      var a = cw / ch;
      plane.scale.setScalar(Math.min(1, Math.max(0.6, a / 1.2)));
    };
    inst.update = function (t) {
      var target = hover ? 1 : (Math.sin(t * 0.75 - 1.1) * 0.5 + 0.5);
      target = Math.max(0, Math.min(1, (target - 0.12) / 0.76));
      fill += (target - fill) * 0.045;
      mat.uniforms.uFill.value = fill; mat.uniforms.uTime.value = t;
      inst.mx += (pointer.x - inst.mx) * 0.05; inst.my += (pointer.y - inst.my) * 0.05;
      plane.rotation.y = -0.34 + Math.sin(t * 0.5) * 0.1 + inst.mx * 0.22;
      plane.rotation.x = 0.1 + Math.sin(t * 0.37) * 0.04 + inst.my * 0.12;
      plane.position.y = Math.sin(t * 0.8) * 0.04;
    };
    return inst;
  }

  /* ---------- site-wide background ---------- */
  function createBg(THREE, canvas) {
    var inst = base(THREE, canvas, { fov: 40, z: 1 });
    var mat = new THREE.ShaderMaterial({
      depthTest: false, depthWrite: false,
      uniforms: {
        uRes: { value: new THREE.Vector2(1, 1) }, uTime: { value: 0 }, uScroll: { value: 0 },
        uMouse: { value: new THREE.Vector2(0.68, 0.6) }, uGain: { value: 1 }
      },
      vertexShader: VS_BG, fragmentShader: FS_BG
    });
    var quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), mat);
    quad.frustumCulled = false;
    inst.scene.add(quad);
    var q = 1, sy = 0, mx = 0.68, my = 0.6;
    inst.layout = function (cw, ch) {
      /* a soft image: never render above CSS resolution, and drop to half on slow devices */
      inst.renderer.setPixelRatio(inst.pr > 1 ? inst.pr * 0.5 : 0.75 * q);
      inst.renderer.setSize(cw, ch, false);
      mat.uniforms.uRes.value.set(cw, ch);
    };
    inst.slow = function () { if (q > 0.7) { q = 0.667; inst.resize(); } };
    inst.minDt = 1 / 30; /* the field drifts slowly: half the frame rate is plenty */
    inst.update = function (t) {
      sy += (w.scrollY / Math.max(1, w.innerHeight) - sy) * 0.08;
      mx += (pointer.x * 0.5 + 0.5 - mx) * 0.05; my += (pointer.y * 0.5 + 0.5 - my) * 0.05;
      mat.uniforms.uTime.value = t; mat.uniforms.uScroll.value = sy; mat.uniforms.uMouse.value.set(mx, my);
      /* full strength behind the hero, calmer behind the reading sections */
      mat.uniforms.uGain.value = 1 - 0.4 * Math.min(1, Math.max(0, (sy - 0.2) / 1.4));
    };
    d.documentElement.classList.add('has-bg');
    return inst;
  }

  /* ---------- boot ---------- */
  var registry = { bg: createBg, knot: createKnot, concept: createConcept };
  function scan(THREE) {
    $$('canvas[data-scene]').forEach(function (canvas) {
      if (canvas.__os) return;
      var name = canvas.getAttribute('data-scene');
      if (name === 'bg' && w.__OS_NO_BG__) return;
      var make = registry[name];
      if (!make) return;
      var inst;
      try { inst = make(THREE, canvas); } catch (e) { if (w.console) console.warn('[OneSolver] scene failed:', e); return; }
      canvas.__os = inst;
      if (reduce || !('IntersectionObserver' in w)) { inst.resize(); return; }
      var io = new IntersectionObserver(function (entries) {
        entries.forEach(function (en) { if (en.isIntersecting) inst.start(); else inst.stop(); });
      }, { rootMargin: '120px' });
      io.observe(canvas);
      d.addEventListener('visibilitychange', function () { if (d.hidden) inst.stop(); else if (canvas.getBoundingClientRect().bottom > 0) inst.start(); });
    });
  }
  function boot() {
    if (!webglOK()) { d.documentElement.classList.add('no-webgl'); return; }
    loadThree().then(scan).catch(function () { d.documentElement.classList.add('no-webgl'); });
  }
  if (d.readyState === 'loading') d.addEventListener('DOMContentLoaded', boot); else boot();
})();

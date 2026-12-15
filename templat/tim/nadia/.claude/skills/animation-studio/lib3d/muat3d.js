// lib3d/muat3d.js — skrip MODUL yang dipasang pipeline: memuat Three.js + GLTFLoader lalu menyerahkannya ke film lewat Tiga3D.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
globalThis.Tiga = { THREE, GLTFLoader };
if (globalThis.__tiga3dSiap) globalThis.__tiga3dSiap(globalThis.Tiga);

import { loadFont as loadMontserrat } from '@remotion/google-fonts/Montserrat'
import { loadFont as loadInter } from '@remotion/google-fonts/Inter'

// Google Fonts (OFL) — sesuai tema default Nadia
export const HEADING = loadMontserrat('normal', { weights: ['800'], subsets: ['latin'] }).fontFamily
export const BODY = loadInter('normal', { weights: ['600'], subsets: ['latin'] }).fontFamily

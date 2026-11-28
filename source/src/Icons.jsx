import React from 'react';
const shapes={
  cube:<><path d="m12 2.8 8.2 4.8v8.8L12 21.2l-8.2-4.8V7.6Z"/><path d="m4.2 7.8 7.8 4.5 7.8-4.5M12 12.3v8.4M8.1 5.1l7.8 4.6"/></>,
  mute:<><path d="M3 9h3.5L11 5v14l-4.5-4H3zM16 9l5.5 6m0-6L16 15"/></>,
  sound:<><path d="M3 9h3.5L11 5v14l-4.5-4H3zM15 8a6 6 0 0 1 0 8m3-11a10 10 0 0 1 0 14"/></>,
  scroll:<><rect x="6" y="2" width="12" height="20" rx="6"/><path d="M12 6v4"/></>,
  layers:<path d="m3 8 9-5 9 5-9 5zM3 12l9 5 9-5M3 16l9 5 9-5"/>,
  menu:<path d="M3 8h18M3 16h18"/>,close:<path d="m5 5 14 14M19 5 5 19"/>,
  reset:<><path d="M19.1 7.2A8 8 0 1 0 20 15M19 3v4.7h-4.7"/></>,
  orbit:<><ellipse cx="12" cy="12" rx="10" ry="5" transform="rotate(-32 12 12)"/><circle cx="12" cy="12" r="3"/><path d="M5 3.5c4-1.2 11.8 8.4 12.3 15.7"/></>,
  pin:<><path d="M18.8 9.7c0 5-6.8 11.1-6.8 11.1S5.2 14.7 5.2 9.7a6.8 6.8 0 1 1 13.6 0Z"/><circle cx="12" cy="9.5" r="2.1"/></>,
  aim:<><circle cx="12" cy="12" r="6.4"/><circle cx="12" cy="12" r="1"/><path d="M12 2v3M12 19v3M2 12h3m14 0h3"/></>,
  prev:<path d="m14.5 5.5-6 6.5 6 6.5"/>,next:<path d="m9.5 5.5 6 6.5-6 6.5"/>,
  plus:<path d="M5 12h14M12 5v14"/>,minus:<path d="M5 12h14"/>
};
export function Icon({name,size=18}) {
  return <svg aria-hidden="true" width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.55" strokeLinecap="round" strokeLinejoin="round">{shapes[name]}</svg>;
}
export function Compass() {
  return <svg className="compass" viewBox="0 0 56 62" aria-label="North reference" role="img"><text x="28" y="9" textAnchor="middle">N</text><g transform="translate(28 35)"><circle r="17.8" fill="none" stroke="currentColor" strokeWidth=".65"/><path d="M-24 0h6m36 0h6M0-23v5m0 36v5" stroke="currentColor" strokeWidth=".75"/><g transform="rotate(24)"><path d="M0-15 4 8 0 5Z" fill="currentColor"/><path d="M0-15-4 8 0 5Z" fill="none" stroke="currentColor" strokeWidth=".8"/></g></g></svg>;
}

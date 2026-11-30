import App from './App.tsx';

// The complete workshop dashboard lives in App.tsx. Render it inside the
// existing role-guarded /manager route without mounting a second auth flow.
export default function Manager() {
  return <div className="manager-portal"><App embedded /></div>;
}

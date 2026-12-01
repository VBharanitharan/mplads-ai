/** Generic seal (NOT the national emblem — this is an unofficial prototype). */
export const Seal = ({ size = 44 }: { size?: number }) => (
  <svg width={size} height={size} viewBox="0 0 48 48" aria-hidden="true">
    <circle cx="24" cy="24" r="22" fill="none" stroke="#d9822b" strokeWidth="2" /><circle cx="24" cy="24" r="17" fill="#0b2a4a" />
    <path d="M12 31h24M14 31V21m6 10V21m8 10V21m6 10V21M11 21h26L24 13z" fill="none" stroke="#fff" strokeWidth="1.8" strokeLinejoin="round" />
  </svg>
);
export const Tricolour = () => <div className="flex h-1.5"><div className="flex-1 bg-saffron" /><div className="flex-1 bg-white" /><div className="flex-1 bg-india" /></div>;
export const Disclaimer = () => <>Prototype on <b>simulated data</b>. Not an official Government of India portal and not integrated with eSAKSHI. Review-priority scores are not probabilities of fraud or findings of wrongdoing.</>;

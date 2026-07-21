import clsx from 'clsx';

interface CardProps {
  className?: string;
  hover?: boolean;
  children: React.ReactNode;
  onClick?: () => void;
  id?: string;
}

function Card({ className, hover = false, children, onClick, id }: CardProps) {
  return (
    <div
      id={id}
      className={clsx(
        'bg-white rounded-card border border-slate-200 shadow-card transition-all duration-200',
        hover && 'hover:shadow-card-hover hover:-translate-y-0.5 hover:border-slate-300 cursor-pointer',
        className
      )}
      onClick={onClick}
    >
      {children}
    </div>
  );
}

interface CardHeaderProps {
  className?: string;
  children: React.ReactNode;
}

Card.Header = function CardHeader({ className, children }: CardHeaderProps) {
  return <div className={clsx('px-6 py-4 border-b border-slate-100', className)}>{children}</div>;
};

interface CardBodyProps {
  className?: string;
  children: React.ReactNode;
}

Card.Body = function CardBody({ className, children }: CardBodyProps) {
  return <div className={clsx('p-6', className)}>{children}</div>;
};

interface CardFooterProps {
  className?: string;
  children: React.ReactNode;
}

Card.Footer = function CardFooter({ className, children }: CardFooterProps) {
  return <div className={clsx('px-6 py-4 border-t border-slate-100', className)}>{children}</div>;
};

export default Card;

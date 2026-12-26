#ifndef UNO_PSV_KSHIM_IOCTL_H
#define UNO_PSV_KSHIM_IOCTL_H

#undef _IOC
#undef _IOR
#undef _IOW
#undef _IOWR

/* Portable Linux-identical _IOR / _IOW / _IOWR bitfield encoding for host kshim verification */
#define _IOC_NRBITS     8U
#define _IOC_TYPEBITS   8U
#define _IOC_SIZEBITS   14U
#define _IOC_DIRBITS    2U

#define _IOC_NRSHIFT    0U
#define _IOC_TYPESHIFT  (_IOC_NRSHIFT + _IOC_NRBITS)
#define _IOC_SIZESHIFT  (_IOC_TYPESHIFT + _IOC_TYPEBITS)
#define _IOC_DIRSHIFT   (_IOC_SIZESHIFT + _IOC_SIZEBITS)

#define _IOC_NONE       0U
#define _IOC_WRITE      1U
#define _IOC_READ       2U

#define _IOC(dir, type, nr, size) \
    (((unsigned int)(dir)  << _IOC_DIRSHIFT)  | \
     ((unsigned int)(type) << _IOC_TYPESHIFT) | \
     ((unsigned int)(nr)   << _IOC_NRSHIFT)   | \
     ((unsigned int)(size) << _IOC_SIZESHIFT))

#define _IOR(type, nr, dtype)  _IOC(_IOC_READ,  (type), (nr), sizeof(dtype))
#define _IOW(type, nr, dtype)  _IOC(_IOC_WRITE, (type), (nr), sizeof(dtype))
#define _IOWR(type, nr, dtype) _IOC(_IOC_READ | _IOC_WRITE, (type), (nr), sizeof(dtype))

#endif /* UNO_PSV_KSHIM_IOCTL_H */

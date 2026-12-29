#ifndef NEXYS_LINUX_KSHIM_H
#define NEXYS_LINUX_KSHIM_H

#ifdef _WIN32
#define WIN32_LEAN_AND_MEAN
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <windows.h>
#endif

#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef uint8_t  u8;
typedef uint16_t u16;
typedef uint32_t u32;
typedef uint64_t u64;
typedef int16_t  s16;
typedef int32_t  s32;
typedef int64_t  s64;
typedef uintptr_t k_ulong_arg_t;

typedef uint8_t  __u8;
typedef uint16_t __u16;
typedef uint32_t __u32;
typedef uint64_t __u64;
typedef int16_t  __s16;
typedef int32_t  __s32;

#ifndef _SSIZE_T_DEFINED
typedef ptrdiff_t ssize_t;
#define _SSIZE_T_DEFINED
#endif

#include <errno.h>
#define __user
#undef EINVAL
#undef EIO
#undef EFAULT
#undef ENODEV
#undef ENOTTY
#undef EPROTO
#undef EBADMSG
#undef ETIMEDOUT
#define EINVAL    22
#define EIO        5
#define EFAULT    14
#define ENODEV    19
#define ENOTTY    25
#define EPROTO    71
#define EBADMSG   74
#define ETIMEDOUT 110

/* Clean Linux _IOC macros overriding winsock definitions */
#undef _IOC
#undef _IO
#undef _IOR
#undef _IOW
#undef _IOWR
#define _IOC(dir,type,nr,size) (((dir) << 30) | ((size) << 16) | ((type) << 8) | (nr))
#define _IOR(type,nr,size)     _IOC(2U, (type), (nr), (uint32_t)sizeof(size))
#define _IOW(type,nr,size)     _IOC(1U, (type), (nr), (uint32_t)sizeof(size))
#define _IOWR(type,nr,size)    _IOC(3U, (type), (nr), (uint32_t)sizeof(size))

struct mutex { int dummy; };
typedef int spinlock_t;
typedef int wait_queue_head_t;
struct miscdevice { int minor; const char *name; };
struct file { int dummy; };
struct device { int dummy; };
struct device_attribute { int dummy; };

struct serdev_device {
    void *drvdata;
    int (*tx_hook)(struct serdev_device *s, const u8 *buf, size_t len);
#ifdef _WIN32
    HANDLE hSerial;
#endif
};

static inline void mutex_init(struct mutex *m) { m->dummy = 0; }
static inline void mutex_lock(struct mutex *m) { (void)m; }
static inline void mutex_unlock(struct mutex *m) { (void)m; }
static inline void spin_lock_init(spinlock_t *l) { *l = 0; }
#define spin_lock_irqsave(l, f)    do { (void)(l); (f) = 0; } while (0)
#define spin_unlock_irqrestore(l, f) do { (void)(l); (void)(f); } while (0)
static inline void init_waitqueue_head(wait_queue_head_t *w) { *w = 0; }
static inline void wake_up_interruptible(wait_queue_head_t *w) { (void)w; }
static inline unsigned long msecs_to_jiffies(unsigned int m) { return m; }
static inline void serdev_device_set_drvdata(struct serdev_device *s, void *d) { s->drvdata = d; }
static inline void *serdev_device_get_drvdata(struct serdev_device *s) { return s->drvdata; }

static inline void usleep_range(unsigned long min_us, unsigned long max_us)
{
    (void)max_us;
#ifdef _WIN32
    if (min_us >= 1000) Sleep((DWORD)(min_us / 1000));
#endif
}

static inline int serdev_device_write_buf(struct serdev_device *s, const u8 *buf, size_t count)
{
    if (s->tx_hook)
        return s->tx_hook(s, buf, count);
    return (int)count;
}

/* Mock fault-injection pointer sentinel for testing -EFAULT */
#define KSHIM_BAD_USER_PTR ((void *)(uintptr_t)0x00000001ULL)

static inline unsigned long copy_to_user(void *to, const void *from, unsigned long n)
{
    if (!to || to == KSHIM_BAD_USER_PTR) return n;
    memcpy(to, from, n);
    return 0;
}

static inline unsigned long copy_from_user(void *to, const void *from, unsigned long n)
{
    if (!from || from == KSHIM_BAD_USER_PTR) return n;
    memcpy(to, from, n);
    return 0;
}

#define sysfs_emit(buf, fmt, ...) snprintf((buf), 4096, (fmt), __VA_ARGS__)

/* Forward hook used inside wait_event_interruptible_timeout when attached to live COM5 */
static int kshim_pump_serial_rx(struct serdev_device *s, unsigned long timeout_ms);

#define wait_event_interruptible_timeout(wq, cond, timeout_ms) \
    ((cond) ? 1L : (kshim_pump_serial_rx(ndev->serdev, (timeout_ms)), ((cond) ? 1L : 0L)))

#endif /* NEXYS_LINUX_KSHIM_H */

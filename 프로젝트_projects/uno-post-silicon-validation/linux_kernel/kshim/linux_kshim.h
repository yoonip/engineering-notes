#ifndef UNO_PSV_LINUX_KSHIM_H
#define UNO_PSV_LINUX_KSHIM_H

/*
 * Clean-Room Linux 6.x Kernel API Shim Header
 * Allows compiling drivers/misc/uno_psv_kmod.c unmodified with `gcc -Wall -Wextra -Werror`
 * for deterministic unit testing, protocol fault-fuzzing, and live COM4 serdev emulation.
 */

#include <errno.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdarg.h>

typedef uint8_t   u8;
typedef uint16_t  u16;
typedef uint32_t  u32;
typedef int64_t   loff_t;
#ifndef _SSIZE_T_DEFINED
typedef ptrdiff_t ssize_t;
#endif

#define __user
#define THIS_MODULE        ((void *)0)
#define GFP_KERNEL         0U
#define MISC_DYNAMIC_MINOR 255

#ifndef EINVAL
#define EINVAL    22
#endif
#ifndef ENOMEM
#define ENOMEM    12
#endif
#ifndef EFAULT
#define EFAULT    14
#endif
#ifndef ENOTTY
#define ENOTTY    25
#endif
#ifndef EPROTO
#define EPROTO    71
#endif
#ifndef EBADMSG
#define EBADMSG   74
#endif
#ifndef ETIMEDOUT
#define ETIMEDOUT 110
#endif

typedef uintptr_t kshim_ulong_t;

#define container_of(ptr, type, member) \
    ((type *)((char *)(ptr) - offsetof(type, member)))

struct device {
    void *driver_data;
};

static inline void dev_set_drvdata(struct device *d, void *p) { d->driver_data = p; }
static inline void *dev_get_drvdata(const struct device *d)   { return d->driver_data; }

struct mutex { int locked; };
static inline void mutex_init(struct mutex *m)   { m->locked = 0; }
static inline void mutex_lock(struct mutex *m)   { m->locked = 1; }
static inline void mutex_unlock(struct mutex *m) { m->locked = 0; }

typedef struct { int dummy; } spinlock_t;
#define spin_lock_init(l)              do { (l)->dummy = 0; } while (0)
#define spin_lock_irqsave(l, flags)    do { (flags) = 0; (void)(l); } while (0)
#define spin_unlock_irqrestore(l, flg) do { (void)(flg); (void)(l); } while (0)

typedef struct { int woken; } wait_queue_head_t;
static inline void init_waitqueue_head(wait_queue_head_t *wq) { wq->woken = 0; }
static inline void wake_up_interruptible(wait_queue_head_t *wq) { wq->woken = 1; }

static inline unsigned long msecs_to_jiffies(unsigned int ms) { return ms; }

/* Hook invoked during wait_event_interruptible_timeout to pump mock or live COM4 RX bytes */
extern void kshim_pump_serdev_rx(unsigned long timeout_ms);

#define wait_event_interruptible_timeout(wq, cond, timeout_ms) \
    ({ \
        long __ret = 0; \
        if (!(cond)) { \
            kshim_pump_serdev_rx((timeout_ms)); \
        } \
        if ((cond)) { __ret = 1; } \
        __ret; \
    })

/* Simulated user-space pointer fault injector: address 0xDEAD0000UL triggers -EFAULT */
#define KSHIM_BAD_USER_PTR ((void *)0xDEAD0000UL)

static inline unsigned long copy_to_user(void *to, const void *from, unsigned long n)
{
    if (to == NULL || to == KSHIM_BAD_USER_PTR)
        return n;
    memcpy(to, from, n);
    return 0;
}

static inline unsigned long copy_from_user(void *to, const void *from, unsigned long n)
{
    if (from == NULL || from == KSHIM_BAD_USER_PTR)
        return n;
    memcpy(to, from, n);
    return 0;
}

static inline int scnprintf(char *buf, size_t size, const char *fmt, ...)
{
    int r;
    va_list ap;
    va_start(ap, fmt);
    r = vsnprintf(buf, size, fmt, ap);
    va_end(ap);
    if (r < 0) return 0;
    return ((size_t)r >= size) ? (int)(size - 1) : r;
}

static inline int sysfs_emit(char *buf, const char *fmt, ...)
{
    int r;
    va_list ap;
    va_start(ap, fmt);
    r = vsnprintf(buf, 4096, fmt, ap);
    va_end(ap);
    return (r < 0) ? 0 : r;
}

struct file {
    void *private_data;
};

struct file_operations {
    void *owner;
    long (*unlocked_ioctl)(struct file *, unsigned int, uintptr_t);
    ssize_t (*read)(struct file *, char *, size_t, loff_t *);
    loff_t (*llseek)(struct file *, loff_t, int);
};

static inline loff_t no_llseek(struct file *f, loff_t o, int w)
{
    (void)f; (void)o; (void)w;
    return 0;
}

struct attribute { const char *name; };
struct device_attribute {
    struct attribute attr;
    ssize_t (*show)(struct device *, struct device_attribute *, char *);
};
struct attribute_group { struct attribute **attrs; };

#define DEVICE_ATTR_RO(_name) \
    struct device_attribute dev_attr_##_name = { .attr = { .name = #_name }, .show = _name##_show }

#define ATTRIBUTE_GROUPS(_name) \
    static const struct attribute_group _name##_group = { .attrs = _name##_attrs }; \
    static const struct attribute_group *_name##_groups[] = { &_name##_group, NULL }

struct miscdevice {
    int minor;
    const char *name;
    const struct file_operations *fops;
    const struct attribute_group **groups;
    struct device *this_device;
    struct device _dev_storage;
};

extern struct miscdevice *g_kshim_registered_misc;

static inline int misc_register(struct miscdevice *m)
{
    m->this_device = &m->_dev_storage;
    g_kshim_registered_misc = m;
    return 0;
}
static inline void misc_deregister(struct miscdevice *m)
{
    if (g_kshim_registered_misc == m)
        g_kshim_registered_misc = NULL;
}

struct serdev_device;
struct serdev_device_ops {
    size_t (*receive_buf)(struct serdev_device *, const u8 *, size_t);
    void (*write_wakeup)(struct serdev_device *);
};

struct serdev_device {
    struct device dev;
    const struct serdev_device_ops *ops;
    int (*backend_write)(struct serdev_device *, const u8 *, size_t);
};

static inline void serdev_device_write_wakeup(struct serdev_device *s) { (void)s; }
static inline void serdev_device_set_drvdata(struct serdev_device *s, void *p) { dev_set_drvdata(&s->dev, p); }
static inline void *serdev_device_get_drvdata(const struct serdev_device *s) { return dev_get_drvdata(&s->dev); }
static inline void serdev_device_set_client_ops(struct serdev_device *s, const struct serdev_device_ops *o) { s->ops = o; }
static inline int serdev_device_open(struct serdev_device *s) { (void)s; return 0; }
static inline void serdev_device_close(struct serdev_device *s) { (void)s; }
static inline unsigned int serdev_device_set_baudrate(struct serdev_device *s, unsigned int b) { (void)s; return b; }
static inline void serdev_device_set_flow_control(struct serdev_device *s, bool e) { (void)s; (void)e; }
static inline int serdev_device_write_buf(struct serdev_device *s, const u8 *buf, size_t cnt)
{
    return s->backend_write ? s->backend_write(s, buf, cnt) : (int)cnt;
}

static inline void *devm_kzalloc(struct device *d, size_t sz, unsigned int gfp)
{
    (void)d; (void)gfp;
    return calloc(1, sz);
}

struct of_device_id { char compatible[64]; };
struct device_driver {
    const char *name;
    const struct of_device_id *of_match_table;
};
struct serdev_device_driver {
    int (*probe)(struct serdev_device *);
    void (*remove)(struct serdev_device *);
    struct device_driver driver;
};

#define MODULE_DEVICE_TABLE(t, n)
#define module_serdev_device_driver(drv) \
    const struct serdev_device_driver *g_kshim_drv_ref = &(drv)
#define MODULE_AUTHOR(s)
#define MODULE_DESCRIPTION(s)
#define MODULE_LICENSE(s)

#endif /* UNO_PSV_LINUX_KSHIM_H */
